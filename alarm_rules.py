def alarms(readings, limits):
    return [{'sensor': name, 'value': value, 'limit': limits[name]} for name, value in sorted(readings.items()) if name in limits and value > limits[name]]
if __name__ == '__main__':
    print(alarms({'temperature': 90, 'vibration': 6, 'pressure': 2}, {'temperature': 80, 'vibration': 5, 'pressure': 3}))
