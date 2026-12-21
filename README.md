# Сквозной CI/CD: от коммита до отката

Лабораторная по официальным [условиям](https://github.com/vladoky/pipeline-lab-students).
Сервис Flask отдаёт версию на `/` и готовность на `/health`.
GitHub Actions проверяет код и собирает образ. Trivy блокирует
публикацию при исправимых HIGH/CRITICAL. Вторая машина получает образы
через Artifactory; проверенный образ копируется из staging в release.

## 1. Проверка на компьютере

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements-dev.txt
ruff check app scripts
(cd app && python -m pytest -q)
(cd app && APP_VERSION=1.0.0 python -m flask --app service:make_app run --port 8080)
```

В другом терминале: `python3 scripts/check_http.py http://127.0.0.1:8080 1.0.0`.
Остановите локальный Flask перед запуском Docker на том же порту.

## 2. Занятие 1: main, GHCR и первичное развёртывание

Проверьте запуски на вкладке Actions. При первом запуске нужен
успешный результат quality, image, smoke и образ в Packages. В образе
из `main` API показывает полный SHA; у пакета должны быть `latest`
и `sha-<SHA>`. Публикация из workflow использует краткоживущий
`GITHUB_TOKEN`, который не нужно сохранять в исходниках.
Проверьте видимость пакета GHCR; для анонимного pull он должен быть Public.

С Docker Compose запустите учебный стенд (`bash scripts/setup_jcr.sh`).
Ключ и пароль генерируются локально в игнорируемом Git каталоге.
Или используйте уже настроенный учебный Artifactory c Docker-репозиториями.
В UI `http://localhost:8082` выполните первичную настройку;
для path-based Docker API используйте `http://localhost:8081`.
Настройте репозитории как в [шаге 6](https://github.com/vladoky/pipeline-lab-students/tree/main/lesson1):
remote `docker-ghcr` → `https://ghcr.io`, virtual `docker` → `docker-ghcr`,
затем local `docker-staging-local` и `docker-release-local`.
Учётные данные вводятся только в UI, `docker login` и конфиг `jf`,
не в команды с открытым паролем, Git или скриншоты.

```bash
export GH_OWNER=zimble111
docker login localhost:8081
docker compose -f docker-compose.virtual.yml pull
docker compose -f docker-compose.virtual.yml up -d
docker compose -f docker-compose.virtual.yml ps
curl -fsS http://127.0.0.1:8080/
curl -fsS http://127.0.0.1:8080/health
docker compose -f docker-compose.virtual.yml down
```

После pull через virtual откройте в Artifactory кэш `docker-ghcr`.
Для независимой проверки прямой pull из GHCR не должен предшествовать
проверке с того же Docker daemon: иначе он мог бы взять слои локально.

## 3. Занятие 2: версии, promotion и откат

Перед проверкой привяжите локальную конфигурацию JFrog CLI с ID `lab`
к тому же Artifactory и убедитесь, что `jf rt ping --server-id=lab`
возвращает OK. Если Artifactory доступен с другого адреса, поменяйте
`ARTIFACTORY_DOCKER` на его Docker endpoint, без `http://`.

```bash
git tag v1.0.0
git push origin v1.0.0
# Дождитесь зелёного CI по v1.0.0. В GHCR проверьте тег 1.0.0.
bash scripts/promotion.sh 1.0.0 "$GH_OWNER"
bash scripts/deploy.sh 1.0.0

# Для второго релиза сделайте заметное изменение, например
# добавьте поле ответа / под условием lane, обновите тест и коммит.
git push origin main
git tag v1.0.1
git push origin v1.0.1
# Дождитесь зелёного CI по v1.0.1.
bash scripts/promotion.sh 1.0.1 "$GH_OWNER"
bash scripts/deploy.sh 1.0.1
curl -fsS http://127.0.0.1:8080/

# Откат: сборка, Trivy и promotion не повторяются.
bash scripts/deploy.sh 1.0.0
curl -fsS http://127.0.0.1:8080/
curl -fsS http://127.0.0.1:8080/health
```

`latest` указывает на последний main и при откате ненадёжен; нужно
фиксировать версию, не перезаписывать релизные теги и сохранять digest.
В CI smoke запускается из digest, а локальный Compose использует
сохранённый тег. Promotion переносит уже проверенный образ на стороне
реестра и позволяет отдельно выдавать права staging и release.

## 4. Что приложить к отчёту

| Пункт | Артефакты фактического прогона |
| --- | --- |
| Занятие 1 | Локальные тесты; зелёное quality; результат сборки/Trivy; GHCR с тегами; вывод pull, `compose ps` и HTTP |
| 1. Кэш | Два лога сопоставимых запусков: один холодный, второй тёплый; время job и шагов. Не сравнивайте разные составы job |
| 2. Версия | Список тегов GHCR и ответ `/` именно из контейнера релизной версии |
| 3. Trivy | Логи полного и filtered-сканов; для оставшейся находки CVE/пакет/версия исправления и решение |
| 4. Диагностика | [Разбор](diagnostic/README.md) и зелёный запуск после исправлений во временной ветке |
| 5. Smoke | Красный запуск с преднамеренным HTTP 500 на `/health` и зелёный после возврата 200 |
| 6. Promotion | Вывод `jf rt docker-promote` и `jf rt s`, Compose из release, ответы HTTP |
| 7. Rollback | Версии до/после и время `pull + up + HTTP` |
| 8. Полный цикл | Зелёный main/теги, пакет GHCR, кэш Artifactory, release-деплой, подтверждённый откат <60 с |

Для эксперимента Trivy без фильтра временно поставьте
`ignore-unfixed: false` на отдельной ветке. У уязвимости без
Fixed Version обновление до последнего пакета текущей ветки может
ничего не исправить. Неблокирующие находки нужно оценивать и
пересматривать отдельно. Конкретный CVE и тайминги записывайте
по фактическим логам, не по примеру отчёта.

Jenkins-демо в исходном задании показывают на занятии; воспроизводить его
в рамках этого GitHub Actions задания не требуется.
