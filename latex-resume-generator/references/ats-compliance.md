# ATS Compliance Guide for LaTeX Resumes

Applicant Tracking Systems (ATS) scan resumes for keywords and parse content into databases. This guide ensures your LaTeX resume passes ATS screening while remaining readable to humans.

## ATS-Critical Requirements

### 1. File Format
- **Best**: PDF compiled from LaTeX with embedded fonts
- **Verify**: PDF must have selectable/copyable text (not image-based)
- **Test**: Copy-paste text from PDF to verify it extracts correctly

### 2. Standard Section Headings

Use these exact headings for maximum ATS compatibility:

| ✅ Use These | ❌ Avoid These |
|-------------|---------------|
| Professional Summary | About Me |
| Executive Summary | Profile |
| Professional Experience | Career Journey |
| Work Experience | My Experience |
| Education | Academic Background |
| Skills | What I Know |
| Core Competencies | Areas of Expertise |
| Key Achievements | Highlights |
| Certifications | Credentials |
| Technical Skills | Tech Stack |

### 3. Contact Information Placement
```latex
% CORRECT: In document body
\begin{center}
    {\fontsize{16pt}{16pt}\selectfont \textbf{CANDIDATE NAME}}\\
    \vspace{3pt}
    \href{mailto:email@domain.com}{email@domain.com} \quad | \quad 
    +91-XXXXXXXXXX \quad | \quad 
    \href{https://linkedin.com/in/username}{linkedin.com/in/username}
\end{center}

% WRONG: In header/footer (ATS may miss this)
\usepackage{fancyhdr}
\lhead{Name} % ATS often ignores headers
```

### 4. Formatting Rules

**DO:**
```latex
% Simple itemize with standard bullets
\begin{itemize}[leftmargin=10pt, noitemsep]
    \item Achievement statement with metrics
\end{itemize}

% Standard section formatting
\section{Professional Experience}
\textbf{Company Name} \hfill \textit{MM/YYYY--MM/YYYY}\\
\textit{Job Title}
```

**DON'T:**
```latex
% Tables for layout (ATS parsing issues)
\begin{tabular}{l|r}
Company & Date \\
\end{tabular}

% Multi-column for main content
\begin{multicols}{2}
% experience content
\end{multicols}

% Graphics/images
\includegraphics{photo.jpg}

% Text boxes
\begin{tcolorbox}
% content
\end{tcolorbox}
```

## Keyword Optimization

### 1. Keyword Extraction Process

From a target job description, extract:
1. **Hard skills**: Technical tools, software, methodologies
2. **Soft skills**: Leadership, communication, problem-solving
3. **Industry terms**: Domain-specific vocabulary
4. **Certifications**: Required/preferred credentials
5. **Job titles**: Exact titles mentioned

### 2. Keyword Placement Strategy

Include keywords in multiple locations (ATS counts frequency):

```latex
% 1. Professional Summary (high priority)
\section{Professional Summary}
Dynamic \textbf{Program Manager} with 15+ years in 
\textbf{project execution}, \textbf{process optimization}, 
and \textbf{cross-functional team leadership}...

% 2. Core Competencies (explicit keyword list)
\section{Core Competencies}
\textbf{Program Management} | \textbf{Lean Six Sigma} | 
\textbf{Stakeholder Management} | \textbf{Data Analytics} | 
\textbf{Strategic Planning} | \textbf{Budget Management}

% 3. Experience bullets (contextual usage)
\item Implemented \textbf{Lean Six Sigma} methodology, 
achieving 25\% reduction in cycle time

% 4. Skills section (comprehensive list)
\section{Skills}
\textbf{Technical:} MS Project, Power BI, SQL, Python, SAP
\textbf{Methodologies:} Agile, Scrum, Lean Six Sigma, DMAIC
```

### 3. Acronym Handling

Include both spelled-out and abbreviated versions:

```latex
% First occurrence: spelled out with acronym
Project Management Professional (PMP)
Key Performance Indicators (KPIs)
Return on Investment (ROI)
Original Equipment Manufacturer (OEM)

% Skills section: can use acronyms
PMP | Six Sigma | ERP | CRM | SQL | BI
```

### 4. Common Keywords by Role

**Program/Project Management:**
```
Program Management, Project Execution, Stakeholder Management,
Cross-functional Teams, Budget Management, Resource Allocation,
Risk Mitigation, Timeline Management, Agile, Scrum, PMP,
Gantt Charts, MS Project, JIRA, Change Management, PMO
```

**Operations/Manufacturing:**
```
Operations Management, Process Optimization, Lean Manufacturing,
Six Sigma, Continuous Improvement, Quality Management, ISO 9001,
Supply Chain, Vendor Management, Cost Reduction, KPIs,
Production Planning, Inventory Management, ERP, SAP
```

**Strategy/Business:**
```
Strategic Planning, Business Development, Market Analysis,
Go-to-Market Strategy, P&L Management, Financial Modeling,
ROI Analysis, Competitive Analysis, Market Research,
Business Transformation, Growth Strategy, M&A
```

**Leadership/Executive:**
```
Executive Leadership, Team Building, Organizational Development,
Change Management, Performance Management, Talent Development,
Board Presentations, C-Suite, Strategic Vision, Culture Building,
Transformation, Turnaround, Scaling Operations
```

## LaTeX-Specific ATS Tips

### 1. Safe Packages
```latex
\usepackage{geometry}     % Page margins
\usepackage{enumitem}     % List formatting
\usepackage{hyperref}     % Links (use carefully)
\usepackage{titlesec}     % Section formatting
\usepackage{charter}      % Professional font
```

### 2. Risky Packages (Use Cautiously)
```latex
\usepackage{multicol}     % May confuse ATS parsing order
\usepackage{paracol}      % Column content parsing issues
\usepackage{graphicx}     % Images ignored by ATS
\usepackage{tikz}         % Graphics ignored
\usepackage{fontspec}     % Custom fonts may not embed
```

### 3. Hyperlink Best Practices
```latex
% GOOD: Display URL text matches destination
\href{https://linkedin.com/in/username}{linkedin.com/in/username}
\href{mailto:email@domain.com}{email@domain.com}

% AVOID: Hidden links (ATS may miss context)
\href{https://linkedin.com/in/username}{LinkedIn}
```

### 4. Date Formatting
```latex
% Consistent, parseable format
\hfill \textit{06/2024--Present}
\hfill \textit{04/2023--05/2024}

% Also acceptable
\hfill \textit{June 2024 -- Present}
\hfill \textit{Apr 2023 -- May 2024}

% Avoid ambiguous formats
\hfill \textit{2024-06}  % Unclear if start or end
```

## ATS Testing Checklist

Before submission, verify:

- [ ] PDF text is selectable and copy-paste works correctly
- [ ] All section headings are standard and recognized
- [ ] Contact information is in document body (not header/footer)
- [ ] No tables used for layout (only for actual tabular data)
- [ ] No multi-column layout for main content
- [ ] No images, graphics, or decorative elements
- [ ] Keywords from job description appear 2-3 times each
- [ ] Both acronyms and spelled-out versions included
- [ ] Dates are in consistent, parseable format
- [ ] Job titles match target role terminology
- [ ] Font is standard and embeds correctly in PDF

## Score Target

Aim for 75%+ match rate when comparing your resume against the job description. Tools like Jobscan can help verify keyword alignment before submission.
