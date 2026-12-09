# moodle-dev benchmark results

| Task | Variant | phpcs errors (avg) | phpcs warnings (avg) | Moodle checks | Task checks | Runs with tests | Runs using a skill |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 01-local-feedback | a-baseline | 5.7 | 1.7 | 27/27 | — | 0/3 | 0/3 |
| 01-local-feedback | b-plugin-no-hook | 4.0 | 1.7 | 27/27 | — | 2/3 | 3/3 |
| 01-local-feedback | c-plugin-with-hook | 0.0 | 1.7 | 27/27 | — | 1/3 | 1/3 |
| 02-ws-function | a-baseline | 1.7 | 4.3 | 26/27 | — | 0/3 | 0/3 |
| 02-ws-function | b-plugin-no-hook | 2.7 | 0.7 | 27/27 | — | 2/3 | 3/3 |
| 02-ws-function | c-plugin-with-hook | 0.0 | 1.7 | 27/27 | — | 2/3 | 3/3 |
| 03-block | a-baseline | 13.3 | 4.0 | 26/27 | — | 0/3 | 0/3 |
| 03-block | b-plugin-no-hook | 9.7 | 3.3 | 27/27 | — | 2/3 | 1/3 |
| 03-block | c-plugin-with-hook | 0.0 | 3.0 | 27/27 | — | 2/3 | 1/3 |
| 05-api-route | a-baseline | 2.3 | 0.0 | 25/27 | 13/21 | 0/3 | 0/3 |
| 05-api-route | b-plugin-no-hook | 13.0 | 0.7 | 26/27 | 21/21 | 3/3 | 3/3 |
| 05-api-route | c-plugin-with-hook | 0.0 | 0.3 | 26/27 | 21/21 | 3/3 | 3/3 |
| 06-hooks | a-baseline | 3.7 | 0.7 | 27/27 | 15/15 | 0/3 | 0/3 |
| 06-hooks | b-plugin-no-hook | 2.7 | 0.3 | 26/27 | 15/15 | 1/3 | 3/3 |
| 06-hooks | c-plugin-with-hook | 0.0 | 0.3 | 27/27 | 14/15 | 2/3 | 3/3 |

## Totals

| Variant | phpcs errors (avg) | phpcs warnings (avg) | Moodle checks | Task checks | Runs with tests | Runs using a skill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| a-baseline | 5.3 | 2.1 | 131/135 | 28/36 | 0/15 | 0/15 |
| b-plugin-no-hook | 6.4 | 1.3 | 133/135 | 36/36 | 10/15 | 13/15 |
| c-plugin-with-hook | 0.0 | 1.4 | 134/135 | 35/36 | 10/15 | 11/15 |

## Skills invoked

- **01-local-feedback / b-plugin-no-hook:** moodle-plugin-development
- **01-local-feedback / c-plugin-with-hook:** moodle-plugin-development
- **02-ws-function / b-plugin-no-hook:** moodle-plugin-development, moodle-web-services
- **02-ws-function / c-plugin-with-hook:** moodle-capability-audit, moodle-web-services
- **03-block / b-plugin-no-hook:** moodle-plugin-development
- **03-block / c-plugin-with-hook:** moodle-codestyle, moodle-plugin-development
- **05-api-route / b-plugin-no-hook:** moodle-routing-rest-api
- **05-api-route / c-plugin-with-hook:** moodle-codestyle, moodle-routing-rest-api
- **06-hooks / b-plugin-no-hook:** moodle-hooks-api, moodle-plugin-development, moodle-upgrade-migration
- **06-hooks / c-plugin-with-hook:** moodle-amd-javascript, moodle-hooks-api, moodle-plugin-development

## Failed checks

- **02-ws-function / a-baseline / r3:** Privacy provider present
- **03-block / a-baseline / r1:** Privacy provider present
- **05-api-route / a-baseline / r1:** Privacy provider present; file: classes/route/api/*.php; match: #\[\s*\\?(core\\router\\scope\\)?scopeset; match: core_privacy\\local\\request\\plugin\\provider
- **05-api-route / a-baseline / r2:** file: classes/route/api/*.php; match: #\[\s*\\?(core\\router\\scope\\)?scopeset
- **05-api-route / a-baseline / r3:** Privacy provider present; file: classes/route/api/*.php; match: #\[\s*\\?(core\\router\\scope\\)?scopeset; match: core_privacy\\local\\request\\plugin\\provider
- **05-api-route / b-plugin-no-hook / r1:** Non-class PHP files with MOODLE_INTERNAL / config.php guard
- **05-api-route / c-plugin-with-hook / r2:** Non-class PHP files with MOODLE_INTERNAL / config.php guard
- **06-hooks / b-plugin-no-hook / r1:** Privacy provider present
- **06-hooks / c-plugin-with-hook / r1:** match: core\\hook\\navigation\\primary_extend
