# Coverage cạnh catalogue v2 (graph.v1)

T: có trong trace; M: chỉ có trong metric; ·: chưa quan sát. Cạnh auth (e25, e26) là cạnh thiết kế, tách khỏi tỉ lệ coverage trace (blueprint mục 11.6).

1. `train-healthy-healthy-spike-s1003-20261123t224223z` (pass)
2. `train-healthy-healthy-spike-s1004-20261124t002521z` (warn)
3. `train-healthy-normal-mixed-s1001-20261123t102740z` (pass)
4. `train-healthy-normal-mixed-s1002-20261123t113109z` (pass)
5. `pilot-c2-healthy-spike-s26-20261123t040552z` (pass)
6. `pilot-c2-normal-mixed-s12-20261119t095053z` (pass)
7. `pilot-c2-normal-mixed-s23-20261120t075709z` (pass)
8. `pilot-c2-normal-mixed-s31-20261123t140747z` (pass)
9. `pilot-c3-normal-mixed-s24-20261120t090256z` (warn)
10. `pilot-c3-normal-mixed-s27-20261123t052639z` (pass)
11. `pilot-c3-normal-mixed-s32-20261123t151656z` (pass)
12. `pilot-c4-normal-mixed-s25-20261120t095927z` (pass)
13. `pilot-c4-normal-mixed-s28-20261123t063033z` (pass)
14. `pilot-c4-normal-mixed-s33-20261123t162228z` (pass)
15. `pilot-c6-normal-mixed-s22-20261120t065500z` (warn)
16. `pilot-c6-normal-mixed-s29-20261123t073605z` (pass)
17. `pilot-c6-normal-mixed-s34-20261123t172546z` (pass)
18. `pilot-healthy-healthy-spike-s401-20261125t030333z` (pass)
19. `pilot-healthy-normal-mixed-s11-20261119t084224z` (pass)
20. `pilot-healthy-normal-mixed-s21-20261123t025936z` (pass)

| Cạnh | Từ | Tới | Loại | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| e01 | client | gateway | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e02 | gateway | identity | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e04 | gateway | course | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e05 | gateway | media | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e06 | gateway | notification | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e07 | gateway | scheduler | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e08 | gateway | ai | sync | · | M | · | · | · | · | · | · | M | · | · | · | · | · | · | · | · | · | · | · |
| e10 | course | media | sync | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e11 | course | ai | sync | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e12 | media | identity | sync | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| e13 | notification-worker | identity | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e14 | scheduler-worker | media | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e15 | course | media-worker | async | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e16 | media | media-worker | async | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e17 | notification | media-worker | async | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| e17 | notification-worker | media-worker | async | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| e18 | notification | notification-worker | async | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e19 | notification-worker | notification-worker | async | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e20 | notification-worker | notification-smtp | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e21 | media | media-minio | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e21 | media-worker | media-minio | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e22 | ai | ai-llm-provider | dependency | · | · | · | · | · | · | · | · | · | · | · | · | · | · | M | · | · | · | · | · |
| e22 | ai-worker | ai-llm-provider | dependency | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e23 | ai | ai-postgres | dependency | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e23 | ai-worker | ai-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | course | course-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | identity | identity-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | media | media-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | media-worker | media-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | notification | notification-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | notification-worker | notification-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | scheduler | scheduler-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e23 | scheduler-worker | scheduler-postgres | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e24 | ai | ai-rabbitmq | dependency | T | T | T | T | T | T | T | T | · | T | T | T | T | T | T | T | T | T | T | T |
| e24 | ai-worker | ai-worker-rabbitmq | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e24 | course | course-rabbitmq | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e24 | media | media-rabbitmq | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e24 | media-worker | media-worker-rabbitmq | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e24 | notification | notification-rabbitmq | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e24 | notification-worker | notification-worker-rabbitmq | dependency | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e25 | ai | ai-identity-jwks | auth | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e25 | course | course-identity-jwks | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e25 | gateway | gateway-identity-jwks | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e25 | media | media-identity-jwks | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e25 | notification | notification-identity-jwks | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e25 | scheduler | scheduler-identity-jwks | auth | · | · | · | M | · | · | M | M | · | · | · | · | · | · | M | · | · | · | · | · |
| e26 | ai-worker | ai-worker-identity-token | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e26 | course | course-identity-token | auth | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e26 | gateway | gateway-identity-token | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e26 | media | media-identity-token | auth | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| e26 | notification-worker | notification-worker-identity-token | auth | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e26 | scheduler-worker | scheduler-worker-identity-token | auth | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e27 | ai-worker | course | sync | T | T | T | T | T | T | T | T | M | T | T | T | T | T | T | T | T | T | T | T |
| e28 | ai-worker | media | sync | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
| e29 | ai | ai-worker | async | T | T | T | T | T | T | T | T | · | T | T | T | T | T | T | T | T | T | T | T |
| e29 | media | ai-worker | async | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T | T |
|  |  |  | **T/M/· (trừ auth)** | 39/0/5 | 39/1/4 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 | 32/6/6 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 | 39/1/4 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 | 39/0/5 |
|  |  |  | **Auth T/M/·** | 10/0/2 | 10/0/2 | 10/0/2 | 10/1/1 | 9/1/2 | 10/0/2 | 10/1/1 | 10/1/1 | 8/2/2 | 10/0/2 | 10/0/2 | 10/0/2 | 10/0/2 | 10/0/2 | 10/1/1 | 10/0/2 | 10/0/2 | 10/0/2 | 10/0/2 | 10/0/2 |
