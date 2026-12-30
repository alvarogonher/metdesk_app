"""Recency-based visual emphasis for exact selected daily mean runs.

No forecast values are combined or changed. The 0z line is split into styled
traces, sharing an existing adjacent 0z endpoint at a style boundary so its own
curve stays continuous. Missing 6z/0z points remain missing in their own runs.
"""
def selected_order(runs):
    """Available selected runs for this model/country; numeric zero is data."""
    return sorted(issue for issue,values in runs.items() if any(v is not None for v in values))

def mean_segments(issue,runs):
    values=list(runs[issue]);latest=max(selected_order(runs),default=issue)
    ordinary={'values':values,'dash':'solid' if issue==latest else 'dot','part':'whole'}
    if latest[11:13]!='06':return [ordinary]
    if issue==latest:return [{**ordinary,'dash':'solid','part':'latest-6z'}]
    if issue!=latest[:10]+'T00:00:00Z':return [ordinary]
    six=runs[latest]
    if len(six)!=len(values):raise ValueError('Selected daily runs must align')
    covered=[v is not None for v in six]
    if not any(covered):return [ordinary]
    overlap=[v if covered[i] else None for i,v in enumerate(values)]
    # Reuse actual neighbouring 0z points only to join its OWN styled segments.
    solid=[v if not covered[i] or (i>0 and not covered[i-1]) or (i+1<len(values) and not covered[i+1]) else None for i,v in enumerate(values)]
    return [segment for segment in (
        {'values':overlap,'dash':'dot','part':'0z-covered-by-6z'},
        {'values':solid,'dash':'solid','part':'0z-beyond-6z'})
        if any(v is not None for v in segment['values'])]
