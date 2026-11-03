
import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:5000';
const TARGET_VUS = Number(__ENV.TARGET_VUS || 2);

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

    const data = JSON.stringify({
        name: 'TestUser',
        age: 20
    });

    const params = {
        headers: { 'Content-Type': 'application/json' }
    };

    const response = http.post(`${BASE_URL}/clients`, data, params);

    check(response, {
        'client created': (r) => r.status === 201
    });

    if (response.status !== 201) {
        sleep(1);
        return;
    }


    const clientId = response.json('id');


    const clientResponse = http.get(`${BASE_URL}/clients/${clientId}`);

    check(clientResponse, {
        'client found': (r) => r.status === 200
    });


    for (let i = 0; i < 8; i++) {
        const listResponse = http.get(`${BASE_URL}/clients`);

        check(listResponse, {
            'clients list loaded': (r) => r.status === 200
        });
    }

    sleep(1);
}
