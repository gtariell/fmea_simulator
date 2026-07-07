def get_scenario():
    return [
        {
            'name': 'comm',
            'failure_rate': 1e-4,
            'mechanisms': [
                {'name': 'Timeout', 'rrf': 100, 'success_prob': 0.99}
            ],
            'mttr': 0.5
        },
        {
            'name': 'computer',
            'failure_rate': 5e-5,
            'mechanisms': [
                {'name': 'Watchdog', 'rrf': 100, 'success_prob': 0.995}
            ],
            'mttr': 0.5
        },
        {
            'name': 'vision',
            'failure_rate': 2e-5,
            'mechanisms': [
                {'name': 'Ensemble', 'rrf': 10, 'success_prob': 0.95}
            ],
            'mttr': 0.5
        },
        {
            'name': 'power',
            'failure_rate': 3e-5,
            'mechanisms': [
                {'name': 'PowerMonitor', 'rrf': 50, 'success_prob': 0.98}
            ],
            'mttr': 1.0
        },
        {
            'name': 'estop',
            'failure_rate': 1e-6,
            'mechanisms': [
                {'name': 'TwoChannel', 'rrf': 1000, 'success_prob': 0.9999}
            ],
            'mttr': 2.0
        },
        {
            'name': 'bfs',
            'failure_rate': 1e-5,
            'mechanisms': [],
            'mttr': 1.0
        },
        {
            'name': 'navigation',
            'failure_rate': 1e-5,
            'mechanisms': [
                {'name': 'GNSS_IMU_Fusion', 'rrf': 50, 'success_prob': 0.98}
            ],
            'mttr': 0.5
        }
    ]