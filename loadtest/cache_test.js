
import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:5000';
const TARGET_VUS = Number(__ENV.TARGET_VUS || 5);

export const options = {
    stages: [
        { duration: '3m', target: TARGET_VUS },
        { duration: '5m', target: TARGET_VUS },
        { duration: '2m', target: 0 }
    ],

    summaryTrendStats: [
        'avg', 'min', 'med', 'max',
        'p(90)', 'p(95)', 'p(99)'
    ]
};

export default function () {
    const response = http.get(`${BASE_URL}/clients`);

    check(response, {
        'clients list loaded': (r) => r.status === 200
    });

    sleep(1);
}
