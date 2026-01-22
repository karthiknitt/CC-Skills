#!/usr/bin/env python3
"""
JD-Resume Tailoring Script
Analyzes job descriptions, extracts keywords, and generates tailored LaTeX resumes.

Usage:
    python tailor_resume.py --jd job_description.txt --resume base_resume.tex --output tailored_resume.tex
    python tailor_resume.py --jd-text "Job description text..." --resume base_resume.tex
    python tailor_resume.py --analyze-jd job_description.txt  # Analysis only

Requirements:
    - Python 3.8+
    - No external dependencies (uses stdlib only)
"""

import re
import json
import argparse
import subprocess
from pathlib import Path
from collections import Counter
from dataclasses import dataclass, field
from typing import List, Dict, Set, Tuple, Optional

# ============================================================================
# KEYWORD DICTIONARIES
# ============================================================================

# Common skill categories and their variations
SKILL_SYNONYMS = {
    'project management': ['project management', 'program management', 'pmo', 'project delivery', 'project execution'],
    'agile': ['agile', 'scrum', 'kanban', 'sprint', 'iterative', 'agile methodology', 'agile development'],
    'lean': ['lean', 'lean manufacturing', 'lean six sigma', 'lean management', 'kaizen', 'continuous improvement'],
    'six sigma': ['six sigma', 'dmaic', 'dfss', 'black belt', 'green belt', 'statistical process control'],
    'data analysis': ['data analysis', 'analytics', 'data-driven', 'business intelligence', 'bi', 'reporting'],
    'stakeholder management': ['stakeholder management', 'stakeholder engagement', 'executive communication', 'c-suite'],
    'budget management': ['budget management', 'financial management', 'p&l', 'cost management', 'budgeting'],
    'team leadership': ['team leadership', 'people management', 'team management', 'direct reports', 'mentoring'],
    'cross-functional': ['cross-functional', 'cross functional', 'matrixed', 'matrix organization', 'collaborative'],
    'risk management': ['risk management', 'risk mitigation', 'risk assessment', 'risk analysis'],
    'change management': ['change management', 'organizational change', 'transformation', 'change leadership'],
    'vendor management': ['vendor management', 'supplier management', 'procurement', 'third-party management'],
    'quality management': ['quality management', 'qms', 'iso', 'quality assurance', 'qa', 'quality control', 'qc'],
    'process improvement': ['process improvement', 'process optimization', 'operational excellence', 'efficiency'],
    'strategic planning': ['strategic planning', 'strategy', 'strategic initiatives', 'roadmap', 'vision'],
}

# Industry-specific keywords
INDUSTRY_KEYWORDS = {
    'healthcare': ['healthcare', 'hospital', 'clinical', 'patient', 'hipaa', 'medical', 'pharma', 'pharmaceutical', 'fda', 'clinical trials', 'health system'],
    'manufacturing': ['manufacturing', 'production', 'plant', 'facility', 'oem', 'assembly', 'fabrication', 'shop floor', 'capacity'],
    'technology': ['software', 'saas', 'cloud', 'aws', 'azure', 'devops', 'api', 'platform', 'product', 'engineering'],
    'finance': ['finance', 'banking', 'investment', 'fintech', 'trading', 'portfolio', 'compliance', 'regulatory'],
    'retail': ['retail', 'e-commerce', 'consumer', 'omnichannel', 'supply chain', 'inventory', 'merchandising'],
    'consulting': ['consulting', 'advisory', 'client', 'engagement', 'deliverables', 'billable', 'practice'],
    'infrastructure': ['infrastructure', 'construction', 'civil', 'engineering', 'capital projects', 'epc'],
}

# Tools and technologies
TOOLS_KEYWORDS = {
    'erp': ['sap', 'oracle', 'erp', 'jde', 'netsuite', 'dynamics'],
    'project_tools': ['jira', 'asana', 'monday', 'ms project', 'smartsheet', 'trello', 'confluence'],
    'data_tools': ['excel', 'power bi', 'tableau', 'sql', 'python', 'r', 'analytics'],
    'collaboration': ['teams', 'slack', 'zoom', 'sharepoint', 'google workspace'],
    'crm': ['salesforce', 'hubspot', 'crm', 'dynamics crm'],
    'cloud': ['aws', 'azure', 'gcp', 'cloud', 'docker', 'kubernetes'],
}

# Certification keywords
CERTIFICATION_KEYWORDS = [
    'pmp', 'project management professional', 'pmi',
    'six sigma', 'black belt', 'green belt', 'lean six sigma',
    'scrum master', 'csm', 'psm', 'safe', 'agile certified',
    'prince2', 'itil', 'capm',
    'mba', 'cpa', 'cfa', 'phr', 'sphr',
    'aws certified', 'azure certified', 'google certified',
    'cissp', 'cism', 'pci',
]

# Action verbs by category
STRONG_ACTION_VERBS = {
    'leadership': ['spearheaded', 'directed', 'orchestrated', 'championed', 'pioneered', 'led', 'established'],
    'achievement': ['achieved', 'delivered', 'exceeded', 'surpassed', 'attained', 'accomplished', 'realized'],
    'improvement': ['optimized', 'streamlined', 'enhanced', 'accelerated', 'transformed', 'revolutionized'],
    'creation': ['developed', 'created', 'designed', 'implemented', 'launched', 'built', 'architected'],
    'analysis': ['analyzed', 'evaluated', 'assessed', 'identified', 'diagnosed', 'investigated'],
    'financial': ['reduced', 'saved', 'increased', 'generated', 'maximized', 'minimized', 'recovered'],
}


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class JDAnalysis:
    """Results from analyzing a job description."""
    raw_text: str
    job_title: str = ""
    company: str = ""
    
    # Requirements
    required_skills: List[str] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    required_experience_years: Optional[int] = None
    required_education: List[str] = field(default_factory=list)
    required_certifications: List[str] = field(default_factory=list)
    
    # Keywords
    primary_keywords: List[str] = field(default_factory=list)  # Must have, high frequency
    secondary_keywords: List[str] = field(default_factory=list)  # Nice to have
    industry_keywords: List[str] = field(default_factory=list)
    tool_keywords: List[str] = field(default_factory=list)
    
    # Metrics mentioned
    budget_scale: Optional[str] = None  # e.g., "$5M+"
    team_size: Optional[str] = None  # e.g., "10+ direct reports"
    
    # All extracted keywords with frequency
    keyword_frequency: Dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            'job_title': self.job_title,
            'company': self.company,
            'required_skills': self.required_skills,
            'preferred_skills': self.preferred_skills,
            'required_experience_years': self.required_experience_years,
            'required_certifications': self.required_certifications,
            'primary_keywords': self.primary_keywords,
            'secondary_keywords': self.secondary_keywords,
            'industry_keywords': self.industry_keywords,
            'tool_keywords': self.tool_keywords,
            'budget_scale': self.budget_scale,
            'team_size': self.team_size,
            'keyword_frequency': self.keyword_frequency,
        }


@dataclass
class TailoringReport:
    """Report on tailoring changes made."""
    keywords_added: List[str] = field(default_factory=list)
    keywords_enhanced: List[str] = field(default_factory=list)
    sections_modified: List[str] = field(default_factory=list)
    match_score_before: float = 0.0
    match_score_after: float = 0.0
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


# ============================================================================
# JD ANALYSIS FUNCTIONS
# ============================================================================

def clean_text(text: str) -> str:
    """Clean and normalize text for analysis."""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep hyphens and slashes
    text = re.sub(r'[^\w\s\-/\.\,\:\;\(\)\+\&\$\%]', '', text)
    return text.strip()


def extract_job_title(text: str) -> str:
    """Extract job title from JD."""
    # Common patterns for job titles
    patterns = [
        r'(?:job title|position|role)\s*[:\-]?\s*([^\n]+)',
        r'^([A-Z][^\.]+(?:Manager|Director|Lead|Engineer|Analyst|Specialist|Coordinator|Executive|VP|President|Officer))',
        r'(?:hiring|seeking|looking for)\s+(?:a|an)?\s*([^\n\.]+)',
    ]
    
    text_lower = text.lower()
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            title = match.group(1).strip()
            # Clean up the title
            title = re.sub(r'\s+', ' ', title)
            if len(title) < 100:  # Reasonable title length
                return title
    
    # Fallback: look for common title patterns in first few lines
    first_lines = text[:500]
    title_words = ['Manager', 'Director', 'Lead', 'Senior', 'Principal', 'Chief', 'Head', 'VP']
    for line in first_lines.split('\n'):
        if any(word in line for word in title_words):
            return line.strip()[:80]
    
    return "Position"


def extract_experience_years(text: str) -> Optional[int]:
    """Extract required years of experience."""
    patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
        r'(?:minimum|at least|requires?)\s+(\d+)\s*(?:years?|yrs?)',
        r'(\d+)\s*-\s*\d+\s*(?:years?|yrs?)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def extract_budget_scale(text: str) -> Optional[str]:
    """Extract budget/financial scale mentioned."""
    patterns = [
        r'\$(\d+(?:\.\d+)?)\s*(?:M|MM|million|B|billion)',
        r'(?:budget|portfolio|p&l)\s+(?:of\s+)?\$?(\d+(?:\.\d+)?)\s*(?:M|MM|million|B|billion)',
        r'(\d+(?:\.\d+)?)\s*(?:M|MM|million|B|billion)\s+(?:budget|portfolio|revenue)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    return None


def extract_team_size(text: str) -> Optional[str]:
    """Extract team size requirements."""
    patterns = [
        r'(?:manage|lead|supervise)\s+(?:a\s+)?(?:team\s+of\s+)?(\d+(?:\-\d+)?)\+?\s*(?:people|employees|staff|members|direct reports)',
        r'(\d+(?:\-\d+)?)\+?\s*(?:direct reports|team members|employees)',
        r'team\s+(?:of\s+)?(\d+(?:\-\d+)?)\+?',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1) + "+"
    return None


def extract_certifications(text: str) -> List[str]:
    """Extract certification requirements."""
    found_certs = []
    text_lower = text.lower()
    
    for cert in CERTIFICATION_KEYWORDS:
        if cert.lower() in text_lower:
            found_certs.append(cert)
    
    return list(set(found_certs))


def extract_keywords(text: str) -> Dict[str, int]:
    """Extract and count all relevant keywords from text."""
    text_lower = text.lower()
    keyword_counts = Counter()
    
    # Check skill synonyms
    for skill_group, variations in SKILL_SYNONYMS.items():
        for variation in variations:
            count = len(re.findall(r'\b' + re.escape(variation) + r'\b', text_lower))
            if count > 0:
                keyword_counts[skill_group] += count
    
    # Check industry keywords
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        for keyword in keywords:
            count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
            if count > 0:
                keyword_counts[keyword] += count
    
    # Check tools
    for category, tools in TOOLS_KEYWORDS.items():
        for tool in tools:
            count = len(re.findall(r'\b' + re.escape(tool) + r'\b', text_lower))
            if count > 0:
                keyword_counts[tool] += count
    
    return dict(keyword_counts)


def identify_required_vs_preferred(text: str, keywords: Dict[str, int]) -> Tuple[List[str], List[str]]:
    """Separate keywords into required vs preferred based on context."""
    required = []
    preferred = []
    
    text_lower = text.lower()
    
    # Find required/preferred sections
    required_section = ""
    preferred_section = ""
    
    req_match = re.search(r'(?:required|must have|requirements?|qualifications?)[:\s]+(.*?)(?:preferred|nice to have|desired|\Z)', 
                          text_lower, re.DOTALL | re.IGNORECASE)
    if req_match:
        required_section = req_match.group(1)
    
    pref_match = re.search(r'(?:preferred|nice to have|desired|bonus)[:\s]+(.*?)(?:\Z|required)', 
                           text_lower, re.DOTALL | re.IGNORECASE)
    if pref_match:
        preferred_section = pref_match.group(1)
    
    for keyword in keywords:
        keyword_lower = keyword.lower()
        if keyword_lower in required_section or (not preferred_section and keyword_lower in text_lower):
            required.append(keyword)
        elif keyword_lower in preferred_section:
            preferred.append(keyword)
        else:
            # Default to required if mentioned prominently
            if keywords[keyword] >= 2:
                required.append(keyword)
            else:
                preferred.append(keyword)
    
    return required, preferred


def analyze_job_description(text: str) -> JDAnalysis:
    """Perform comprehensive analysis of a job description."""
    analysis = JDAnalysis(raw_text=text)
    
    # Clean text
    cleaned_text = clean_text(text)
    
    # Extract basic info
    analysis.job_title = extract_job_title(text)
    analysis.required_experience_years = extract_experience_years(text)
    analysis.budget_scale = extract_budget_scale(text)
    analysis.team_size = extract_team_size(text)
    analysis.required_certifications = extract_certifications(text)
    
    # Extract all keywords
    analysis.keyword_frequency = extract_keywords(text)
    
    # Categorize keywords
    required, preferred = identify_required_vs_preferred(text, analysis.keyword_frequency)
    analysis.required_skills = required
    analysis.preferred_skills = preferred
    
    # Identify primary keywords (high frequency or in requirements)
    sorted_keywords = sorted(analysis.keyword_frequency.items(), key=lambda x: x[1], reverse=True)
    analysis.primary_keywords = [k for k, v in sorted_keywords[:10] if v >= 2 or k in required]
    analysis.secondary_keywords = [k for k, v in sorted_keywords[10:20]]
    
    # Industry detection
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in text.lower():
                if industry not in analysis.industry_keywords:
                    analysis.industry_keywords.append(industry)
                break
    
    # Tool detection
    for category, tools in TOOLS_KEYWORDS.items():
        for tool in tools:
            if tool.lower() in text.lower():
                if tool not in analysis.tool_keywords:
                    analysis.tool_keywords.append(tool)
    
    return analysis


# ============================================================================
# RESUME TAILORING FUNCTIONS
# ============================================================================

def extract_latex_sections(latex_content: str) -> Dict[str, str]:
    """Extract sections from LaTeX resume."""
    sections = {}
    
    # Common section patterns
    section_patterns = [
        (r'\\section\*?\{([^}]+)\}(.*?)(?=\\section|\\end\{document\})', 'section'),
        (r'\\textbf\{\\large\s*([^}]+)\}(.*?)(?=\\textbf\{\\large|\\end\{document\})', 'textbf'),
    ]
    
    for pattern, _ in section_patterns:
        matches = re.findall(pattern, latex_content, re.DOTALL)
        for match in matches:
            section_name = match[0].strip()
            section_content = match[1].strip()
            sections[section_name] = section_content
    
    return sections


def calculate_match_score(resume_text: str, jd_analysis: JDAnalysis) -> float:
    """Calculate how well resume matches JD keywords."""
    resume_lower = resume_text.lower()
    
    total_keywords = len(jd_analysis.primary_keywords) + len(jd_analysis.secondary_keywords)
    if total_keywords == 0:
        return 0.0
    
    matches = 0
    
    # Primary keywords worth more
    for keyword in jd_analysis.primary_keywords:
        if keyword.lower() in resume_lower:
            matches += 2  # Weight primary keywords higher
    
    for keyword in jd_analysis.secondary_keywords:
        if keyword.lower() in resume_lower:
            matches += 1
    
    # Normalize score
    max_score = len(jd_analysis.primary_keywords) * 2 + len(jd_analysis.secondary_keywords)
    return min(100, (matches / max_score) * 100) if max_score > 0 else 0


def enhance_summary_for_jd(summary: str, jd_analysis: JDAnalysis) -> str:
    """Enhance professional summary with JD keywords."""
    # Extract first sentence pattern
    lines = summary.strip().split('\n')
    
    # Build keyword-rich opening
    title = jd_analysis.job_title
    years = jd_analysis.required_experience_years or "10+"
    
    # Get top skills to include
    top_skills = jd_analysis.primary_keywords[:4]
    
    # Get industry
    industry = jd_analysis.industry_keywords[0] if jd_analysis.industry_keywords else ""
    
    # Create enhanced summary template
    if industry:
        enhanced = f"Results-driven {title} with {years}+ years driving excellence in {industry} environments. "
    else:
        enhanced = f"Results-driven {title} with {years}+ years of progressive experience in complex environments. "
    
    if top_skills:
        enhanced += f"Expert in {', '.join(top_skills[:3])}"
        if len(top_skills) > 3:
            enhanced += f", and {top_skills[3]}"
        enhanced += ". "
    
    if jd_analysis.budget_scale:
        enhanced += f"Proven track record managing portfolios of {jd_analysis.budget_scale}. "
    
    if jd_analysis.team_size:
        enhanced += f"Experienced leading teams of {jd_analysis.team_size} professionals. "
    
    return enhanced


def suggest_competencies_reorder(current_competencies: List[str], jd_analysis: JDAnalysis) -> List[str]:
    """Suggest reordered competencies based on JD priority."""
    # Parse current competencies
    comp_list = []
    for comp in current_competencies:
        comp_list.extend([c.strip() for c in re.split(r'[|,]', comp)])
    
    # Score each competency by JD relevance
    scored_comps = []
    for comp in comp_list:
        score = 0
        comp_lower = comp.lower()
        
        for pk in jd_analysis.primary_keywords:
            if pk.lower() in comp_lower:
                score += 3
        
        for sk in jd_analysis.secondary_keywords:
            if sk.lower() in comp_lower:
                score += 1
        
        scored_comps.append((comp, score))
    
    # Sort by score descending
    scored_comps.sort(key=lambda x: x[1], reverse=True)
    
    return [comp for comp, _ in scored_comps]


def generate_tailored_latex(base_latex: str, jd_analysis: JDAnalysis) -> Tuple[str, TailoringReport]:
    """Generate tailored LaTeX resume based on JD analysis."""
    report = TailoringReport()
    
    # Calculate initial match score
    report.match_score_before = calculate_match_score(base_latex, jd_analysis)
    
    tailored_latex = base_latex
    
    # 1. Update professional summary/title if present
    # Look for title line and update it
    title_pattern = r'\\textbf\{([^}]+(?:Manager|Director|Lead|Engineer)[^}]*)\}'
    if jd_analysis.job_title:
        def replace_title(match):
            return f'\\textbf{{{jd_analysis.job_title}}}'
        
        # Only replace first occurrence (usually the header title)
        new_latex = re.sub(title_pattern, replace_title, tailored_latex, count=1)
        if new_latex != tailored_latex:
            report.sections_modified.append('Title/Header')
            tailored_latex = new_latex
    
    # 2. Add keywords to skills section if missing
    skills_section_pattern = r'(\\section\*?\{(?:Skills|Technical Skills|Core Competencies)[^}]*\})(.*?)(?=\\section|\\end\{document\})'
    match = re.search(skills_section_pattern, tailored_latex, re.DOTALL | re.IGNORECASE)
    
    if match:
        skills_section = match.group(2)
        keywords_to_add = []
        
        for keyword in jd_analysis.primary_keywords[:8]:
            if keyword.lower() not in skills_section.lower():
                keywords_to_add.append(keyword)
                report.keywords_added.append(keyword)
        
        # Add missing keywords
        if keywords_to_add:
            # Find a good place to insert (usually in a pipe-separated list)
            insert_point = skills_section.rfind('\\\\')
            if insert_point == -1:
                insert_point = len(skills_section)
            
            new_skills = ' | '.join(keywords_to_add)
            new_skills_section = skills_section[:insert_point] + f' | {new_skills}' + skills_section[insert_point:]
            tailored_latex = tailored_latex.replace(skills_section, new_skills_section)
            report.sections_modified.append('Skills/Competencies')
    
    # 3. Ensure certifications are highlighted
    for cert in jd_analysis.required_certifications:
        if cert.lower() not in tailored_latex.lower():
            report.warnings.append(f"Missing certification: {cert}")
    
    # 4. Add suggestions based on analysis
    if jd_analysis.budget_scale and jd_analysis.budget_scale.lower() not in tailored_latex.lower():
        report.suggestions.append(f"Consider adding budget scale metrics ({jd_analysis.budget_scale})")
    
    if jd_analysis.team_size and jd_analysis.team_size not in tailored_latex:
        report.suggestions.append(f"Consider highlighting team size ({jd_analysis.team_size})")
    
    # Calculate final match score
    report.match_score_after = calculate_match_score(tailored_latex, jd_analysis)
    
    # Add industry-specific suggestions
    for industry in jd_analysis.industry_keywords:
        if industry not in tailored_latex.lower():
            report.suggestions.append(f"Consider adding industry context: {industry}")
    
    return tailored_latex, report


def generate_keyword_optimized_resume(
    candidate_info: dict,
    jd_analysis: JDAnalysis,
    template_path: Optional[Path] = None
) -> str:
    """Generate a fully keyword-optimized LaTeX resume from scratch."""
    
    # Default template structure
    latex_template = r'''%% ATS-Optimized Resume - Tailored for: {job_title}
%% Generated by LaTeX Resume Tailoring Script

\documentclass[10pt, a4paper]{{article}}
\usepackage[top=0.8cm, bottom=0.8cm, left=0.8cm, right=0.8cm]{{geometry}}
\usepackage{{enumitem}}
\usepackage{{hyperref}}
\usepackage{{charter}}
\usepackage{{titlesec}}

\pagestyle{{empty}}
\setlength{{\parindent}}{{0pt}}
\hypersetup{{colorlinks=true, linkcolor=black, urlcolor=black}}

% Section formatting
\titleformat{{\section}}{{\large\bfseries}}{{}}{{0em}}{{}}[\titlerule]
\titlespacing*{{\section}}{{0pt}}{{6pt}}{{4pt}}

\begin{{document}}

%% HEADER
\begin{{center}}
\textbf{{\LARGE {name}}}\\[2pt]
\textbf{{{job_title}}}\\[4pt]
{contact_line}
\end{{center}}

%% PROFESSIONAL SUMMARY
\section*{{Professional Summary}}
{summary}

%% CORE COMPETENCIES
\section*{{Core Competencies}}
{competencies}

%% KEY ACHIEVEMENTS
\section*{{Key Achievements}}
\begin{{itemize}}[leftmargin=10pt, noitemsep, topsep=0pt, label=$\bullet$]
{achievements}
\end{{itemize}}

%% PROFESSIONAL EXPERIENCE
\section*{{Professional Experience}}
{experience}

%% EDUCATION
\section*{{Education}}
{education}

%% CERTIFICATIONS
\section*{{Certifications}}
{certifications}

%% TECHNICAL SKILLS
\section*{{Technical Skills}}
{skills}

\end{{document}}
'''
    
    # Build competencies with JD keywords prioritized
    all_competencies = candidate_info.get('competencies', [])
    jd_competencies = jd_analysis.primary_keywords[:6]
    
    # Merge and deduplicate
    final_competencies = []
    for comp in jd_competencies:
        final_competencies.append(comp.title())
    for comp in all_competencies:
        if comp.lower() not in [c.lower() for c in final_competencies]:
            final_competencies.append(comp)
    
    competencies_str = ' | '.join(final_competencies[:12])
    
    # Build summary with JD keywords
    summary = f"Results-driven {jd_analysis.job_title} with {candidate_info.get('years_experience', '10+')} years "
    if jd_analysis.industry_keywords:
        summary += f"of expertise in {jd_analysis.industry_keywords[0]} environments. "
    else:
        summary += "of progressive experience in complex business environments. "
    
    if jd_analysis.primary_keywords:
        summary += f"Expert in {', '.join(jd_analysis.primary_keywords[:3])}. "
    
    if jd_analysis.budget_scale:
        summary += f"Proven track record managing {jd_analysis.budget_scale} initiatives. "
    
    # Format the template
    latex_content = latex_template.format(
        job_title=jd_analysis.job_title,
        name=candidate_info.get('name', 'Your Name'),
        contact_line=candidate_info.get('contact', 'email@example.com | +1-XXX-XXX-XXXX | City, State'),
        summary=summary,
        competencies=competencies_str,
        achievements=candidate_info.get('achievements', '\\item Achievement 1\n\\item Achievement 2'),
        experience=candidate_info.get('experience', '% Add experience here'),
        education=candidate_info.get('education', '% Add education here'),
        certifications=candidate_info.get('certifications', '% Add certifications here'),
        skills=candidate_info.get('skills', '% Add technical skills here'),
    )
    
    return latex_content


def compile_latex(tex_file: Path, output_dir: Optional[Path] = None) -> Tuple[bool, str]:
    """Compile LaTeX file to PDF."""
    if output_dir is None:
        output_dir = tex_file.parent
    
    try:
        # Run pdflatex twice for references
        for _ in range(2):
            result = subprocess.run(
                ['pdflatex', '-interaction=nonstopmode', '-output-directory', str(output_dir), str(tex_file)],
                capture_output=True,
                text=True,
                timeout=60
            )
        
        pdf_file = output_dir / tex_file.with_suffix('.pdf').name
        if pdf_file.exists():
            return True, str(pdf_file)
        else:
            return False, result.stderr
    
    except subprocess.TimeoutExpired:
        return False, "Compilation timed out"
    except FileNotFoundError:
        return False, "pdflatex not found. Please install TeX Live or MiKTeX."
    except Exception as e:
        return False, str(e)


# ============================================================================
# REPORT GENERATION
# ============================================================================

def generate_analysis_report(jd_analysis: JDAnalysis) -> str:
    """Generate human-readable JD analysis report."""
    report = []
    report.append("=" * 70)
    report.append("JOB DESCRIPTION ANALYSIS REPORT")
    report.append("=" * 70)
    report.append("")
    
    report.append(f"Job Title: {jd_analysis.job_title}")
    if jd_analysis.required_experience_years:
        report.append(f"Required Experience: {jd_analysis.required_experience_years}+ years")
    if jd_analysis.budget_scale:
        report.append(f"Budget Scale: {jd_analysis.budget_scale}")
    if jd_analysis.team_size:
        report.append(f"Team Size: {jd_analysis.team_size}")
    
    report.append("")
    report.append("-" * 40)
    report.append("PRIMARY KEYWORDS (Must Have)")
    report.append("-" * 40)
    for kw in jd_analysis.primary_keywords:
        freq = jd_analysis.keyword_frequency.get(kw, 0)
        report.append(f"  • {kw} (mentioned {freq}x)")
    
    report.append("")
    report.append("-" * 40)
    report.append("SECONDARY KEYWORDS (Nice to Have)")
    report.append("-" * 40)
    for kw in jd_analysis.secondary_keywords:
        report.append(f"  • {kw}")
    
    if jd_analysis.required_certifications:
        report.append("")
        report.append("-" * 40)
        report.append("CERTIFICATIONS MENTIONED")
        report.append("-" * 40)
        for cert in jd_analysis.required_certifications:
            report.append(f"  • {cert}")
    
    if jd_analysis.tool_keywords:
        report.append("")
        report.append("-" * 40)
        report.append("TOOLS & TECHNOLOGIES")
        report.append("-" * 40)
        for tool in jd_analysis.tool_keywords:
            report.append(f"  • {tool}")
    
    if jd_analysis.industry_keywords:
        report.append("")
        report.append("-" * 40)
        report.append("INDUSTRY CONTEXT")
        report.append("-" * 40)
        for ind in jd_analysis.industry_keywords:
            report.append(f"  • {ind}")
    
    report.append("")
    report.append("=" * 70)
    report.append("OPTIMIZATION RECOMMENDATIONS")
    report.append("=" * 70)
    report.append("")
    report.append("1. Include ALL primary keywords in your resume")
    report.append("2. Use exact phrases from the job description")
    report.append("3. Add metrics that match the scale mentioned")
    report.append("4. Prioritize competencies in this order:")
    for i, kw in enumerate(jd_analysis.primary_keywords[:5], 1):
        report.append(f"   {i}. {kw}")
    
    report.append("")
    
    return "\n".join(report)


def generate_tailoring_report(report: TailoringReport) -> str:
    """Generate human-readable tailoring report."""
    lines = []
    lines.append("=" * 70)
    lines.append("RESUME TAILORING REPORT")
    lines.append("=" * 70)
    lines.append("")
    
    lines.append(f"Match Score: {report.match_score_before:.1f}% → {report.match_score_after:.1f}%")
    lines.append(f"Improvement: +{report.match_score_after - report.match_score_before:.1f}%")
    lines.append("")
    
    if report.sections_modified:
        lines.append("-" * 40)
        lines.append("SECTIONS MODIFIED")
        lines.append("-" * 40)
        for section in report.sections_modified:
            lines.append(f"  ✓ {section}")
        lines.append("")
    
    if report.keywords_added:
        lines.append("-" * 40)
        lines.append("KEYWORDS ADDED")
        lines.append("-" * 40)
        for kw in report.keywords_added:
            lines.append(f"  + {kw}")
        lines.append("")
    
    if report.warnings:
        lines.append("-" * 40)
        lines.append("⚠ WARNINGS")
        lines.append("-" * 40)
        for warning in report.warnings:
            lines.append(f"  ⚠ {warning}")
        lines.append("")
    
    if report.suggestions:
        lines.append("-" * 40)
        lines.append("💡 SUGGESTIONS")
        lines.append("-" * 40)
        for suggestion in report.suggestions:
            lines.append(f"  → {suggestion}")
        lines.append("")
    
    return "\n".join(lines)


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Analyze job descriptions and tailor resumes for ATS optimization',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Analyze a job description
  python tailor_resume.py --analyze-jd job_posting.txt
  
  # Tailor an existing resume
  python tailor_resume.py --jd job_posting.txt --resume my_resume.tex --output tailored.tex
  
  # Analyze JD from text directly
  python tailor_resume.py --jd-text "Senior Program Manager with 10+ years..."
'''
    )
    
    parser.add_argument('--jd', type=Path, help='Path to job description file')
    parser.add_argument('--jd-text', type=str, help='Job description text directly')
    parser.add_argument('--resume', type=Path, help='Path to base LaTeX resume')
    parser.add_argument('--output', type=Path, help='Output path for tailored resume')
    parser.add_argument('--analyze-jd', type=Path, help='Analyze JD only (no resume tailoring)')
    parser.add_argument('--compile', action='store_true', help='Compile to PDF after tailoring')
    parser.add_argument('--json', action='store_true', help='Output analysis in JSON format')
    
    args = parser.parse_args()
    
    # Get JD text
    jd_text = None
    if args.analyze_jd:
        jd_text = args.analyze_jd.read_text()
    elif args.jd:
        jd_text = args.jd.read_text()
    elif args.jd_text:
        jd_text = args.jd_text
    
    if not jd_text:
        parser.print_help()
        return
    
    # Analyze JD
    print("Analyzing job description...")
    jd_analysis = analyze_job_description(jd_text)
    
    if args.json:
        print(json.dumps(jd_analysis.to_dict(), indent=2))
        return
    
    # If only analyzing JD
    if args.analyze_jd or not args.resume:
        print(generate_analysis_report(jd_analysis))
        return
    
    # Tailor resume
    if args.resume:
        print(f"Loading resume from {args.resume}...")
        base_latex = args.resume.read_text()
        
        print("Tailoring resume...")
        tailored_latex, tailoring_report = generate_tailored_latex(base_latex, jd_analysis)
        
        # Determine output path
        output_path = args.output or args.resume.with_stem(args.resume.stem + '_tailored')
        
        # Write tailored resume
        output_path.write_text(tailored_latex)
        print(f"Tailored resume saved to: {output_path}")
        
        # Print report
        print(generate_tailoring_report(tailoring_report))
        
        # Compile if requested
        if args.compile:
            print("Compiling to PDF...")
            success, result = compile_latex(output_path)
            if success:
                print(f"PDF generated: {result}")
            else:
                print(f"Compilation failed: {result}")


if __name__ == '__main__':
    main()
