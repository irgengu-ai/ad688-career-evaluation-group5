"""Build the website pages from the team's single report source.
Run from the project folder: py build_site_pages.py
Does not change final_report.qmd or index.qmd.
"""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
source = (root / 'final_report.qmd').read_text(encoding='utf-8-sig')
body = re.split(r'^---\s*$', source, maxsplit=2, flags=re.M)[2].strip()
# The headings below are the headings in the existing report.
headings = [
    'Introduction', 'Data and methods', 'Market baseline', 'Skill-gap analysis',
    'Career evaluation scorecard', 'What drives advertised salary', 'Recommendations',
    'Limitations and next steps', 'Team contributions', 'Reproducing this report',
]
positions = []
for heading in headings:
    match = re.search(r'^# ' + re.escape(heading) + r'(?: \{[^\n]*\})?\s*$', body, re.M)
    if match is None:
        raise SystemExit(f'Missing report section: {heading}')
    positions.append(match)
sections = {name: body[m.end():positions[i+1].start() if i+1<len(positions) else len(body)].strip()
            for i,(name,m) in enumerate(zip(headings,positions))}
blocks = {}
for cell in re.findall(r'^```\{python\}\n.*?^```\s*$', body, re.M | re.S):
    label = re.search(r'^#\| label: (.+)$',cell,re.M)
    if label:
        blocks[label.group(1).strip()] = cell.strip()

def hidden(label):
    return blocks[label].replace('```{python}\n','```{python}\n#| include: false\n',1)

# A fresh Jupyter kernel starts for each page. Include prerequisites invisibly.
# Career evaluation needs skills and team_mean, but does not need demand charts.
# Reuse the exact original cells, with their output suppressed.
setup = hidden('setup')
panel = hidden('build-panel')
team = hidden('fig-demand') + '\n\n' + hidden('tbl-team-skills')
links = {
    '@sec-model':'[Final Analytics](final_analytics.qmd)',
    '@sec-calibration':'[the calibration check](data_preparation.qmd#sec-calibration)',
    '@sec-limitations':'[Limitations and next steps](final_recommendations.qmd#sec-limitations)',
    '@sec-provenance':'[Data provenance](data_preparation.qmd#sec-provenance)',
}
def resolve_links(text, filename):
    for old,new in links.items():
        text = text.replace(old,new)
    return text

note = ('::: {.callout-note}\n'
        'The industry-specific market figures on this page are projections, not verified '
        'job-level observations. See [Data provenance](data_preparation.qmd#sec-provenance).\n'
        ':::\n')
model_note = ('::: {.callout-note}\n'
              'This model is fitted to a reconstructed panel, not independent observed '
              'software publishing job postings. See [Data provenance](data_preparation.qmd#sec-provenance).\n'
              ':::\n')

def page(filename,title,content,prereqs=(),notice=''):
    header = f'---\ntitle: "{title}"\n'
    if prereqs or '```{python}' in content:
        header += 'jupyter: python3\n'
    header += '---\n\n'
    text = header + (notice+'\n' if notice else '') + '\n\n'.join(prereqs) + ('\n\n' if prereqs else '') + resolve_links(content,filename) + '\n'
    (root / filename).write_text(text,encoding='utf-8')

page('introduction.qmd','Introduction',sections['Introduction'])
page('data_preparation.qmd','Data Preparation',sections['Data and methods'],[setup])
page('market_baseline.qmd','Market Baseline',sections['Market baseline'],[setup,panel],note)
page('skill_gap_analysis.qmd','Skill Gap Analysis',sections['Skill-gap analysis'],[setup],note)
page('career_evaluation.qmd','Career Evaluation',sections['Career evaluation scorecard'],[setup,team])
page('final_analytics.qmd','Final Analytics',sections['What drives advertised salary'],[setup,panel],model_note)
rec = (sections['Recommendations'] + '\n\n## Limitations and next steps {#sec-limitations}\n\n' +
       sections['Limitations and next steps'].replace('\n## Next steps','\n### Next steps') +
       '\n\n## Team contributions {#sec-contributions}\n\n' + sections['Team contributions'])
page('final_recommendations.qmd','Recommendations',rec,[setup],note)
print('Created 7 website pages from final_report.qmd.')
