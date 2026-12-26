"""Detect sustained alarm episodes using configurable consecutive-sample debounce and report their duration and maximum readings per sensor."""
from alarm_rules import alarms

def base_run(data):
    limits = data['limits']
    required = data.get('consecutive', 2)
    if required < 1:
        raise ValueError('Positive debounce')
    streak = {k: 0 for k in limits}
    peak = {k: None for k in limits}
    events = []
    trace = []
    for i, sample in enumerate(data['samples']):
        active = {r['sensor']: r for r in alarms(sample, limits)}
        for name in limits:
            if name in active:
                streak[name] += 1
                v = active[name]['value']
                peak[name] = v if peak[name] is None else max(peak[name], v)
                if streak[name] == required:
                    events.append({'sensor': name, 'start': i - required + 1, 'confirmed': i, 'value': v})
            else:
                streak[name] = 0
        trace.append({'sample': i, 'active_sensors': sorted(active)})
    return {'alarms': events, 'trace': trace, 'exceeded_peak': peak, 'sensors_with_confirmed_alarm': sorted({e['sensor'] for e in events})}


from alarm_lifecycle import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
