## PostgreSQL Automatic Failover Test

- Initial primary: todo-postgres-2
- Simulated failure by deleting the primary pod.
- CloudNativePG detected the primary failure.
- Automatically promoted todo-postgres-1 as the new primary.
- Kubernetes recreated the failed pod.
- All 3 PostgreSQL instances returned to a healthy state.
- Verified that all 4 existing TODO records remained accessible
  through the backend API.

Result: Automatic failover and data persistence verified.
