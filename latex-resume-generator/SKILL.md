---
name: latex-resume-generator
description: Professional LaTeX resume generator with JD tailoring for mid-to-senior management professionals. Creates ATS-compliant, consulting-grade resumes using STAR methodology. Use when (1) Creating or improving LaTeX resumes/CVs, (2) Tailoring resumes to specific job descriptions, (3) Optimizing keyword density for ATS systems, (4) Helping career-break returnees, (5) Targeting consulting, manufacturing, healthcare, tech, or infrastructure roles.
---

# LaTeX Resume Generator with JD Tailoring

Generate professional, ATS-compliant resumes in LaTeX targeting middle and senior management roles. Includes powerful job description analysis and resume tailoring capabilities. Based on consulting-grade resume writing practices from McKinsey, BCG, and Bain.

## Quick Start

### Creating a New Resume
1. Gather candidate information (experience, achievements, skills)
2. Use the template in `assets/resume-template.tex`
3. Apply STAR methodology for bullet points (see references/star-methodology.md)
4. Validate ATS compliance using guidelines in references/ats-compliance.md
5. Compile with `pdflatex` or use `scripts/compile_resume.py`

### Tailoring to a Job Description
1. Obtain the target job description
2. Use `scripts/tailor_resume.py` to analyze JD and optimize resume
3. Review tailoring report for match score improvement
4. Compile tailored resume to PDF
5. See `references/jd-tailoring-guide.md` for detailed strategies

## JD Tailoring Feature

The tailoring system analyzes job descriptions and optimizes resumes for maximum ATS match rate.

### How It Works

1. **JD Analysis**: Extract keywords, requirements, certifications, budget scale, team size
2. **Keyword Mapping**: Identify primary (must-have) vs secondary (nice-to-have) keywords
3. **Gap Analysis**: Identify missing keywords and skills
4. **Resume Optimization**: Inject keywords, reorder competencies, enhance summary
5. **Match Scoring**: Calculate before/after ATS match percentage

### Using the Tailoring Script

```bash
# Analyze a job description (outputs keyword analysis)
python scripts/tailor_resume.py --analyze-jd job_posting.txt

# Tailor resume to JD and compile PDF
python scripts/tailor_resume.py --jd job_posting.txt --resume base_resume.tex --output tailored.tex --compile

# Get JSON output for programmatic use
python scripts/tailor_resume.py --analyze-jd job_posting.txt --json
```

### Tailoring Workflow

```
┌─────────────────────┐     ┌─────────────────────┐
│  Job Description    │────▶│   JD Analyzer       │
└─────────────────────┘     └──────────┬──────────┘
                                       │
                                       ▼
┌─────────────────────┐     ┌─────────────────────┐
│  Base Resume.tex    │────▶│  Keyword Optimizer  │
└─────────────────────┘     └──────────┬──────────┘
                                       │
                                       ▼
                            ┌─────────────────────┐
                            │  Tailored Resume    │
                            │  + Match Report     │
                            └──────────┬──────────┘
                                       │
                                       ▼
                            ┌─────────────────────┐
                            │  Compiled PDF       │
                            └─────────────────────┘
```

### Key Tailoring Principles

1. **Mirror Job Title**: Match your title to JD if experience aligns
2. **Front-load Keywords**: Place primary keywords in summary and first bullets
3. **Use Exact Phrases**: Copy terminology directly from JD
4. **Match Scale**: Align your metrics with JD expectations ($5M budget → highlight $5M+ experience)
5. **Include Acronyms + Full Terms**: "Project Management Professional (PMP)"

### Keyword Frequency Targets

| Keyword Type | Frequency | Placement |
|-------------|-----------|-----------|
| Primary (job title, core skills) | 3-5x | Summary, headers, first bullets |
| Secondary (tools, methodologies) | 2-3x | Skills, experience bullets |
| Tertiary (soft skills) | 1-2x | Summary, competencies |

## Core Principles

### Consulting-Grade Standards
- **One-page rule** for most professionals (up to 2 pages for 15+ years experience, max 3 pages for extensive executive careers)
- **Quantified impact**: Every achievement must have metrics
- **Simple layout**: Single-column, no graphics, no images
- **Clean typography**: 10-12pt font, 0.5-1 inch margins
- **Reverse chronological**: Most recent experience first

### ATS Compliance (Critical)
- Use standard section headings: "Professional Summary", "Experience", "Education", "Skills"
- Avoid tables, columns, text boxes, graphics
- Include both spelled-out terms and acronyms (e.g., "Project Management Professional (PMP)")
- Use standard fonts: Charter, Computer Modern, Times, Arial
- Save as PDF with selectable text

### STAR Methodology for Bullet Points
Transform responsibilities into achievements:
- **Situation**: Context/challenge faced
- **Task**: Your responsibility
- **Action**: Specific steps taken
- **Result**: Quantified outcome

Example transformation:
- WEAK: "Managed team projects"
- STRONG: "Spearheaded a team of 12 engineers to deliver a $1.2M software project 2 weeks ahead of schedule and 15% under budget"

## Resume Structure

```
1. HEADER (Name, Contact Info)
2. PROFESSIONAL SUMMARY (3-4 lines, keyword-rich)
3. CORE COMPETENCIES (8-12 key skills in 2-3 lines)
4. KEY ACHIEVEMENTS (4-6 top quantified wins)
5. PROFESSIONAL EXPERIENCE (reverse chronological)
6. EDUCATION (degrees, certifications)
7. SKILLS (technical & soft skills)
8. [OPTIONAL] CERTIFICATIONS, PUBLICATIONS, EXTRACURRICULAR
```

## Career Break Handling

For candidates returning from sabbatical:

```latex
\textbf{Career Sabbatical / Professional Development} \hfill \textit{MM/YYYY--MM/YYYY}\\
\textit{Focus: [Upskilling/Family/Personal Development]}
\begin{itemize}[leftmargin=10pt, noitemsep, topsep=0pt, label=-]
    \item Completed [Course/Certification] from [Institution]
    \item Developed [Skill] through [Activity/Project]
    \item [Any freelance, volunteer, or project work]
\end{itemize}
```

Key principles:
- Be honest and transparent about the break
- Frame positively with skills/activities pursued
- Show continuous learning and industry relevance
- Position at top of experience if recent, or chronologically

## LaTeX Best Practices

### ATS-Friendly Formatting
```latex
\documentclass[10pt, a4paper]{article}
\usepackage[top=1.0cm, bottom=1.0cm, left=1.0cm, right=1.0cm]{geometry}
\usepackage{enumitem}
\usepackage{hyperref}
\usepackage{charter}  % Clean, professional font
\pagestyle{empty}
\setlength{\parindent}{0pt}
```

### Avoid These LaTeX Features
- Multi-column layouts (`paracol`, `multicol` for main content)
- Tables for layout (use only for tabular data)
- Graphics packages (`graphicx` for photos)
- Fancy fonts (`fontspec` with decorative fonts)
- Colors (beyond black text)
- Headers/footers with critical info

### Page Break Control
```latex
% Prevent orphaned section headers
\usepackage{needspace}
\needspace{4\baselineskip}

% Keep sections together
\begin{samepage}
\section{Experience}
% content
\end{samepage}
```

## Bundled Resources

- **assets/resume-template.tex**: Ready-to-use ATS-compliant template
- **scripts/compile_resume.py**: Compile and validate LaTeX resume
- **scripts/tailor_resume.py**: JD analysis and resume tailoring script
- **references/star-methodology.md**: Detailed STAR writing guide with examples
- **references/ats-compliance.md**: ATS keyword optimization guide
- **references/action-verbs.md**: 200+ power verbs by category
- **references/career-break-guide.md**: Strategies for gap explanation
- **references/jd-tailoring-guide.md**: Comprehensive JD tailoring strategies

## Workflow

### Standard Resume Creation
1. **Information Gathering**: Collect work history, achievements, metrics
2. **Keyword Analysis**: Extract relevant keywords from target job descriptions
3. **Draft Content**: Write STAR-formatted bullet points
4. **Template Population**: Fill template with content
5. **ATS Validation**: Check keyword density and formatting
6. **Compilation**: Generate PDF with `pdflatex`
7. **Review**: Ensure < 3 pages, all sections complete

### JD-Tailored Resume
1. **Get JD**: Obtain job description text
2. **Analyze**: Run `tailor_resume.py --analyze-jd job.txt` to extract keywords
3. **Review Analysis**: Check primary/secondary keywords, certifications, scale
4. **Tailor**: Run `tailor_resume.py --jd job.txt --resume base.tex --output tailored.tex`
5. **Review Report**: Check match score improvement and suggestions
6. **Manual Enhancement**: Apply additional suggestions from report
7. **Compile**: Generate PDF with `--compile` flag or `pdflatex`
8. **Final Review**: Verify keyword placement and readability

## Common Metrics to Include

| Category | Metrics |
|----------|---------|
| Cost | Savings ($), budget managed, cost reduction (%) |
| Time | Timeline reduction, faster delivery, efficiency gains |
| Scale | Team size, project value, facility size (sq ft) |
| Growth | Revenue increase (%), market share, customer growth |
| Quality | Error reduction (%), satisfaction scores, compliance rates |

## Quick Reference: Section Headings (ATS-Safe)

Use these exact headings for maximum ATS compatibility:
- Professional Summary / Executive Summary
- Core Competencies / Key Skills
- Professional Experience / Work Experience
- Education
- Certifications
- Technical Skills
- Achievements / Key Achievements
