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
