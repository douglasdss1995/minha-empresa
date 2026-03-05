-include .env
export

setup:
	uv venv -c
	uv sync --all-extras
	uv run pre-commit install

check:
	uv run manage.py check
	uv run ruff check --fix .
	uv run ruff format .

server:
	uv run manage.py runserver

migrations:
	uv run manage.py makemigrations

migrate:
	uv run manage.py migrate

shell:
	uv run manage.py shell


BACKUP_PATH ?= "sale.backup"

restore-db: ## Drop, create and restore database, run migrate and load-menu
	psql -U $(DB_USER) -h $(DB_HOST) -p $(DB_PORT) -c 'DROP DATABASE IF EXISTS $(DB_NAME)'
	psql -U $(DB_USER) -h $(DB_HOST) -p $(DB_PORT) -c 'CREATE DATABASE $(DB_NAME)'
	pg_restore -U $(DB_USER) -h $(DB_HOST) -p $(DB_PORT) -d $(DB_NAME) $(BACKUP_PATH)
	$(PYTHON) manage.py createsuperuser --username douglas --name douglas
	make migrate
