from alarm_rules import alarms
assert alarms({'a': 3, 'b': 1}, {'a': 2, 'b': 2}) == [{'sensor': 'a', 'value': 3, 'limit': 2}]
assert alarms({'a': 2}, {'a': 2}) == []
print('Alarm tests passed')
