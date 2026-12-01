# Coverage cạnh catalogue v2 (graph.v1)

T: có trong trace; M: chỉ có trong metric; ·: chưa quan sát. Cạnh auth (e25, e26) là cạnh thiết kế, tách khỏi tỉ lệ coverage trace (blueprint mục 11.6).

1. `validation-healthy-normal-mixed-s2002-20261123t091816z` (pass)
2. `validation-healthy-healthy-spike-s2003-20261123t123352z` (warn)
3. `validation-c2-normal-mixed-s2001-20261123t182901z` (pass)
4. `validation-c3-normal-mixed-s2001-20261123t193231z` (pass)
5. `validation-c4-normal-mixed-s2001-20261123t203506z` (pass)
6. `validation-c6-normal-mixed-s2001-20261123t213759z` (pass)

| Cạnh | Từ | Tới | Loại | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| e01 | client | gateway | sync | T | T | T | T | T | T |
| e02 | gateway | identity | sync | T | T | T | T | T | T |
| e04 | gateway | course | sync | T | T | T | T | T | T |
| e05 | gateway | media | sync | T | T | T | T | T | T |
| e06 | gateway | notification | sync | T | T | T | T | T | T |
| e07 | gateway | scheduler | sync | · | T | · | T | T | T |
| e08 | gateway | ai | sync | · | M | · | · | · | · |
| e10 | course | media | sync | T | T | T | T | T | T |
| e11 | course | ai | sync | T | T | T | T | T | T |
| e12 | media | identity | sync | · | · | · | · | · | · |
| e13 | notification-worker | identity | sync | T | T | T | T | T | T |
| e14 | scheduler-worker | media | sync | · | T | · | T | T | T |
| e15 | course | media-worker | async | T | T | T | T | T | T |
| e16 | media | media-worker | async | T | T | T | T | T | T |
| e17 | notification | media-worker | async | · | · | · | · | · | · |
| e17 | notification-worker | media-worker | async | · | · | · | · | · | · |
| e18 | notification | notification-worker | async | T | T | T | T | T | T |
| e19 | notification-worker | notification-worker | async | T | T | T | T | T | T |
| e20 | notification-worker | notification-smtp | dependency | T | T | T | T | T | T |
| e21 | media | media-minio | dependency | T | T | T | T | T | T |
| e21 | media-worker | media-minio | dependency | T | T | T | T | T | T |
| e22 | ai | ai-llm-provider | dependency | · | · | · | · | · | · |
| e22 | ai-worker | ai-llm-provider | dependency | T | T | T | T | T | T |
| e23 | ai | ai-postgres | dependency | T | T | T | T | T | T |
| e23 | ai-worker | ai-postgres | dependency | T | T | T | T | T | T |
| e23 | course | course-postgres | dependency | T | T | T | T | T | T |
| e23 | identity | identity-postgres | dependency | T | T | T | T | T | T |
| e23 | media | media-postgres | dependency | T | T | T | T | T | T |
| e23 | media-worker | media-postgres | dependency | T | T | T | T | T | T |
| e23 | notification | notification-postgres | dependency | T | T | T | T | T | T |
| e23 | notification-worker | notification-postgres | dependency | T | T | T | T | T | T |
| e23 | scheduler | scheduler-postgres | dependency | · | T | · | T | T | T |
| e23 | scheduler-worker | scheduler-postgres | dependency | · | T | · | T | T | T |
| e24 | ai | ai-rabbitmq | dependency | T | T | T | T | T | T |
| e24 | ai-worker | ai-worker-rabbitmq | dependency | T | T | T | T | T | T |
| e24 | course | course-rabbitmq | dependency | T | T | T | T | T | T |
| e24 | media | media-rabbitmq | dependency | T | T | T | T | T | T |
| e24 | media-worker | media-worker-rabbitmq | dependency | T | T | T | T | T | T |
| e24 | notification | notification-rabbitmq | dependency | T | T | T | T | T | T |
| e24 | notification-worker | notification-worker-rabbitmq | dependency | T | T | T | T | T | T |
| e25 | ai | ai-identity-jwks | auth | T | T | T | T | T | T |
| e25 | course | course-identity-jwks | auth | T | T | T | T | T | T |
| e25 | gateway | gateway-identity-jwks | auth | T | T | T | T | T | T |
| e25 | media | media-identity-jwks | auth | T | T | T | T | T | T |
| e25 | notification | notification-identity-jwks | auth | T | T | T | T | T | T |
| e25 | scheduler | scheduler-identity-jwks | auth | · | · | · | · | · | · |
| e26 | ai-worker | ai-worker-identity-token | auth | T | T | T | T | T | T |
| e26 | course | course-identity-token | auth | T | T | T | T | T | T |
| e26 | gateway | gateway-identity-token | auth | T | T | T | T | T | T |
| e26 | media | media-identity-token | auth | · | · | · | · | · | · |
| e26 | notification-worker | notification-worker-identity-token | auth | T | T | T | T | T | T |
| e26 | scheduler-worker | scheduler-worker-identity-token | auth | · | M | · | T | T | T |
| e27 | ai-worker | course | sync | T | T | T | T | T | T |
| e28 | ai-worker | media | sync | T | T | T | T | T | T |
| e29 | ai | ai-worker | async | T | T | T | T | T | T |
| e29 | media | ai-worker | async | T | T | T | T | T | T |
|  |  |  | **T/M/· (trừ auth)** | 35/0/9 | 39/1/4 | 35/0/9 | 39/0/5 | 39/0/5 | 39/0/5 |
|  |  |  | **Auth T/M/·** | 9/0/3 | 9/1/2 | 9/0/3 | 10/0/2 | 10/0/2 | 10/0/2 |
