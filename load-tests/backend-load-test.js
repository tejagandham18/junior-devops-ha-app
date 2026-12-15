
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 5,
  duration: '60s',
};

export default function () {
  const response = http.get('http://junior-devops-backend.junior-devops.svc.cluster.local:5001/health');

  check(response, {
    'status is 200': (r) => r.status === 200,
    'database is connected': (r) =>
      r.json('database') === 'connected',
  });

  sleep(1);
}
