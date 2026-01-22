#!/usr/bin/env python3
"""
LaTeX Resume Compiler and Validator
Compiles LaTeX resume to PDF and performs ATS compliance checks.
"""

import subprocess
import sys
import os
import re
from pathlib import Path
from typing import List, Tuple, Dict


class ResumeValidator:
    """Validates resume for ATS compliance and best practices."""
    
    # Standard ATS-friendly section headings
    STANDARD_SECTIONS = {
        'summary': ['professional summary', 'executive summary', 'summary', 'profile'],
        'experience': ['professional experience', 'work experience', 'experience', 'employment history'],
        'education': ['education', 'academic background', 'qualifications'],
        'skills': ['skills', 'technical skills', 'core competencies', 'key skills', 'competencies'],
        'certifications': ['certifications', 'certificates', 'credentials', 'professional certifications'],
        'achievements': ['key achievements', 'achievements', 'accomplishments', 'highlights'],
    }
    
    # Problematic LaTeX packages/commands for ATS
    RISKY_PATTERNS = [
        (r'\\includegraphics', 'Images may not be parsed by ATS'),
        (r'\\begin\{multicols\}', 'Multi-column layouts can confuse ATS parsing'),
        (r'\\begin\{paracol\}', 'Parallel columns can confuse ATS parsing'),
        (r'\\begin\{tabular\}.*\n.*\\\\.*\\\\', 'Tables for layout may cause parsing issues'),
        (r'\\begin\{tcolorbox\}', 'Colored boxes may not render in ATS'),
        (r'\\textcolor\{', 'Colored text may not be visible in ATS'),
        (r'\\lhead\{|\\rhead\{|\\chead\{', 'Header content may be ignored by ATS'),
        (r'\\lfoot\{|\\rfoot\{|\\cfoot\{', 'Footer content may be ignored by ATS'),
    ]
    
    # Strong action verbs (positive indicators)
    STRONG_VERBS = [
        'spearheaded', 'led', 'managed', 'directed', 'orchestrated', 'championed',
        'developed', 'implemented', 'achieved', 'delivered', 'established',
        'transformed', 'optimized', 'streamlined', 'accelerated', 'generated',
        'reduced', 'increased', 'improved', 'launched', 'created', 'designed',
        'executed', 'pioneered', 'negotiated', 'formulated', 'analyzed'
    ]
    
    # Weak phrases to avoid
    WEAK_PATTERNS = [
        (r'responsible for', 'Replace with action verb'),
        (r'worked on', 'Replace with specific action verb'),
        (r'helped with', 'Replace with "supported" or specific contribution'),
        (r'duties included', 'Replace with achievement statements'),
        (r'was involved in', 'Replace with active role description'),
    ]
    
    def __init__(self, tex_content: str):
        self.content = tex_content
        self.issues: List[Tuple[str, str]] = []  # (severity, message)
        self.suggestions: List[str] = []
        self.stats: Dict[str, any] = {}
    
    def validate(self) -> bool:
        """Run all validation checks. Returns True if resume passes."""
        self._check_sections()
        self._check_risky_patterns()
        self._check_weak_language()
        self._check_quantification()
        self._check_contact_info()
        self._analyze_length()
        self._check_action_verbs()
        
        # Return True if no critical issues
        critical_count = sum(1 for sev, _ in self.issues if sev == 'CRITICAL')
        return critical_count == 0
    
    def _check_sections(self):
        """Check for standard section headings."""
        content_lower = self.content.lower()
        found_sections = []
        
        for section_type, variations in self.STANDARD_SECTIONS.items():
            found = False
            for variation in variations:
                if f'\\section{{{variation}}}' in content_lower or \
                   f'\\section*{{{variation}}}' in content_lower:
                    found = True
                    found_sections.append(section_type)
                    break
            
            # Critical sections
            if not found and section_type in ['experience', 'education']:
                self.issues.append(('CRITICAL', f'Missing standard "{section_type}" section'))
            elif not found and section_type in ['summary', 'skills']:
                self.issues.append(('WARNING', f'Consider adding "{section_type}" section'))
        
        self.stats['sections_found'] = found_sections
    
    def _check_risky_patterns(self):
        """Check for LaTeX patterns that may cause ATS issues."""
        for pattern, message in self.RISKY_PATTERNS:
            if re.search(pattern, self.content, re.IGNORECASE):
                self.issues.append(('WARNING', f'ATS Risk: {message}'))
    
    def _check_weak_language(self):
        """Check for weak phrases that should be replaced."""
        for pattern, suggestion in self.WEAK_PATTERNS:
            matches = re.findall(pattern, self.content, re.IGNORECASE)
            if matches:
                self.issues.append(('WARNING', f'Weak language found: "{pattern}" - {suggestion}'))
    
    def _check_quantification(self):
        """Check for quantified achievements (numbers, percentages, currency)."""
        # Count metrics
        numbers = len(re.findall(r'\b\d+[,\d]*\b', self.content))
        percentages = len(re.findall(r'\d+\s*[%\\%]', self.content))
        currency = len(re.findall(r'[\$£€₹][\d,]+|INR\s*[\d,]+|USD\s*[\d,]+', self.content))
        
        total_metrics = numbers + percentages + currency
        self.stats['metrics_count'] = total_metrics
        
        if total_metrics < 5:
            self.issues.append(('WARNING', f'Low quantification: Only {total_metrics} metrics found. Add more numbers/percentages.'))
        elif total_metrics >= 15:
            self.suggestions.append(f'Good quantification: {total_metrics} metrics found')
    
    def _check_contact_info(self):
        """Check for properly formatted contact information."""
        has_email = bool(re.search(r'\\href\{mailto:', self.content))
        has_phone = bool(re.search(r'\\href\{tel:|[\+]?\d[\d\s-]{8,}', self.content))
        has_linkedin = bool(re.search(r'linkedin\.com', self.content, re.IGNORECASE))
        
        if not has_email:
            self.issues.append(('WARNING', 'No email address detected'))
        if not has_phone:
            self.issues.append(('WARNING', 'No phone number detected'))
        if not has_linkedin:
            self.suggestions.append('Consider adding LinkedIn profile URL')
        
        self.stats['contact_info'] = {'email': has_email, 'phone': has_phone, 'linkedin': has_linkedin}
    
    def _analyze_length(self):
        """Analyze document length and estimate pages."""
        # Count meaningful content lines (excluding LaTeX commands)
        lines = self.content.split('\n')
        content_lines = [l for l in lines if l.strip() and not l.strip().startswith('%')]
        
        # Rough estimate: ~50 lines per page for typical resume formatting
        estimated_pages = len(content_lines) / 50
        self.stats['estimated_pages'] = round(estimated_pages, 1)
        self.stats['content_lines'] = len(content_lines)
        
        if estimated_pages > 3:
            self.issues.append(('WARNING', f'Resume may exceed 3 pages (est. {estimated_pages:.1f} pages). Consider condensing.'))
        elif estimated_pages > 2:
            self.suggestions.append(f'Resume is approximately {estimated_pages:.1f} pages - acceptable for senior professionals')
    
    def _check_action_verbs(self):
        """Check for usage of strong action verbs."""
        content_lower = self.content.lower()
        found_verbs = [v for v in self.STRONG_VERBS if v in content_lower]
        
        self.stats['strong_verbs'] = found_verbs
        self.stats['strong_verb_count'] = len(found_verbs)
        
        if len(found_verbs) < 5:
            self.issues.append(('WARNING', f'Limited action verbs ({len(found_verbs)}). Use more powerful verbs.'))
        else:
            self.suggestions.append(f'Good use of action verbs: {len(found_verbs)} strong verbs found')
    
    def get_report(self) -> str:
        """Generate validation report."""
        report = []
        report.append("=" * 60)
        report.append("RESUME VALIDATION REPORT")
        report.append("=" * 60)
        
        # Issues
        if self.issues:
            report.append("\n📋 ISSUES FOUND:")
            for severity, message in sorted(self.issues, key=lambda x: 0 if x[0] == 'CRITICAL' else 1):
                icon = "🔴" if severity == 'CRITICAL' else "🟡"
                report.append(f"  {icon} [{severity}] {message}")
        else:
            report.append("\n✅ No issues found!")
        
        # Suggestions
        if self.suggestions:
            report.append("\n💡 SUGGESTIONS:")
            for suggestion in self.suggestions:
                report.append(f"  ✓ {suggestion}")
        
        # Statistics
        report.append("\n📊 STATISTICS:")
        report.append(f"  • Estimated pages: {self.stats.get('estimated_pages', 'N/A')}")
        report.append(f"  • Content lines: {self.stats.get('content_lines', 'N/A')}")
        report.append(f"  • Quantified metrics: {self.stats.get('metrics_count', 'N/A')}")
        report.append(f"  • Strong action verbs: {self.stats.get('strong_verb_count', 'N/A')}")
        
        report.append("\n" + "=" * 60)
        
        return "\n".join(report)


def compile_latex(tex_file: str, output_dir: str = None) -> Tuple[bool, str]:
    """
    Compile LaTeX file to PDF using pdflatex.
    
    Args:
        tex_file: Path to .tex file
        output_dir: Optional output directory for PDF
    
    Returns:
        Tuple of (success: bool, message: str)
    """
    tex_path = Path(tex_file)
    
    if not tex_path.exists():
        return False, f"File not found: {tex_file}"
    
    if not tex_path.suffix == '.tex':
        return False, f"Not a .tex file: {tex_file}"
    
    # Set output directory
    if output_dir:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = tex_path.parent
    
    # Run pdflatex (twice for references)
    try:
        for run in range(2):
            result = subprocess.run(
                ['pdflatex', '-interaction=nonstopmode', '-output-directory', str(out_path), str(tex_path)],
                capture_output=True,
                text=True,
                timeout=60
            )
        
        pdf_file = out_path / tex_path.with_suffix('.pdf').name
        
        if pdf_file.exists():
            return True, f"Successfully compiled: {pdf_file}"
        else:
            return False, f"Compilation failed. Check log file for errors.\n{result.stdout[-1000:]}"
    
    except subprocess.TimeoutExpired:
        return False, "Compilation timed out after 60 seconds"
    except FileNotFoundError:
        return False, "pdflatex not found. Please install texlive-latex-base or similar."


def main():
    """Main entry point for resume compilation and validation."""
    if len(sys.argv) < 2:
        print("Usage: python compile_resume.py <resume.tex> [--validate-only] [--output-dir DIR]")
        print("\nOptions:")
        print("  --validate-only   Only validate, don't compile")
        print("  --output-dir DIR  Specify output directory for PDF")
        sys.exit(1)
    
    tex_file = sys.argv[1]
    validate_only = '--validate-only' in sys.argv
    output_dir = None
    
    if '--output-dir' in sys.argv:
        idx = sys.argv.index('--output-dir')
        if idx + 1 < len(sys.argv):
            output_dir = sys.argv[idx + 1]
    
    # Read and validate
    try:
        with open(tex_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    
    print("Validating resume...")
    validator = ResumeValidator(content)
    is_valid = validator.validate()
    print(validator.get_report())
    
    if validate_only:
        sys.exit(0 if is_valid else 1)
    
    # Compile if validation passed or only warnings
    if is_valid or all(sev != 'CRITICAL' for sev, _ in validator.issues):
        print("\nCompiling LaTeX to PDF...")
        success, message = compile_latex(tex_file, output_dir)
        print(message)
        sys.exit(0 if success else 1)
    else:
        print("\n❌ Compilation skipped due to critical issues. Fix issues and retry.")
        sys.exit(1)


if __name__ == '__main__':
    main()
