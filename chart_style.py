"""One visual style for mean runs, members and bands across weather metrics."""
import run_lines

def ranked_mean_style(issue,runs):
    ordered=run_lines.selected_order(runs)
    index=ordered.index(issue) if issue in ordered else 0
    return mean_style(issue in ordered[-2:],index,len(ordered))

def mean_style(current,index,total):
    return {'width':3.8 if current else 2.0,
            'opacity':1 if current else .25+.4*(index+1)/max(1,total)}

def member_style(model,member,historical=False):
    control=member=='control'
    color='#94a3b8' if control else '#60a5fa'
    if historical:color='#f59e0b' if control else '#fb923c'
    return {'line':{'color':color,'width':1.5 if control else .8},
            'opacity':.65 if control else .25}

def band_style(model,lo,hi,historical=False):
    rgb='37,99,235'
    if historical:rgb='249,115,22'
    opacity={(5,95):.035,(10,90):.07,(25,75):.12}[(lo,hi)]
    return {'line':{'width':.8,'color':f'rgba({rgb},.25)'},
            'fillcolor':f'rgba({rgb},{opacity})'}

def median_line(color,historical=False):
    return {'color':'#f97316' if historical else color,'width':1.8,'dash':'dot'}
