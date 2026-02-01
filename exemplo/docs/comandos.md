# startproject
Cria a estrutura inicial de um projeto Django.

```bash 
django-admin startproject nome_projeto
django-admin startproject nome_projeto .  # Cria na pasta atual
```


# startapp
Comandos de Banco de Dados
Cria uma nova aplicação dentro do projeto.

```bash 
python manage.py startapp nome_app
```

# makemigrations

```bash 
python manage.py makemigrations              # Todas as apps
python manage.py makemigrations nome_app     # App específica
python manage.py makemigrations --empty nome_app  # Migração vazia
python manage.py makemigrations --name descricao_migracao nome_app
Cria arquivos de migração baseados nas mudanças dos models.
migrate
```

```bash 
python manage.py migrate                     # Aplica todas migrações
python manage.py migrate nome_app           # App específica
python manage.py migrate nome_app 0005      # Até migração específica
python manage.py migrate nome_app zero      # Reverte todas migrações
Aplica as migrações no banco de dados.
showmigrations
```

```bash 
python manage.py showmigrations
python manage.py showmigrations nome_app
Lista status das migrações (aplicadas marcadas com [X]).
sqlmigrate
```

```bash 
python manage.py sqlmigrate nome_app 0001
Mostra o SQL que será executado em uma migração.
Comandos do Servidor
runserver
```

```bash 
python manage.py runserver                   # Porta 8000 padrão
python manage.py runserver 8080             # Porta customizada
python manage.py runserver 0.0.0.0:8000     # Aceita conexões externas
Inicia o servidor de desenvolvimento.
Comandos de Shell e Testes
shell
```

```bash 
python manage.py shell
python manage.py shell --command="from app.models import Model"
Abre shell Python interativo com Django configurado.
dbshell
```

```bash 
python manage.py dbshell
Abre o cliente do banco de dados configurado.
test
```

```bash 
python manage.py test                        # Todos os testes
python manage.py test nome_app              # App específica
python manage.py test nome_app.tests.TestClass
python manage.py test --keepdb              # Mantém BD de teste
python manage.py test --parallel            # Execução paralela
Executa a suite de testes.
Comandos de Usuários
createsuperuser
```

```bash 
python manage.py createsuperuser
python manage.py createsuperuser --username admin --email admin@example.com
Cria usuário administrador para o Django Admin.
changepassword
```

```bash 
python manage.py changepassword username
Altera senha de um usuário específico.
Comandos de Arquivos Estáticos
collectstatic
```

```bash 
python manage.py collectstatic
python manage.py collectstatic --noinput    # Sem confirmação
python manage.py collectstatic --clear      # Limpa antes de coletar
Coleta arquivos estáticos para STATIC_ROOT (importante em produção).
Comandos de Limpeza e Manutenção
flush
```

```bash 
python manage.py flush
Remove todos os dados do banco de dados.
clearsessions
```

```bash 
python manage.py clearsessions
Limpa sessões expiradas do banco de dados.
Comandos de Inspeção
check
```

```bash 
python manage.py check
python manage.py check --deploy             # Verifica configurações de produção
python manage.py check --tag security       # Apenas verificações de segurança
Verifica problemas no projeto sem fazer migrações.
inspectdb
```

```bash 
python manage.py inspectdb > models.py
python manage.py inspectdb nome_tabela
Gera models a partir de um banco de dados existente (útil para legacy).
diffsettings
```

```bash 
python manage.py diffsettings
Mostra diferenças entre settings.py atual e padrão do Django.
Comandos Úteis para Desenvolvimento
dumpdata
```

```bash 
python manage.py dumpdata > backup.json
python manage.py dumpdata nome_app > app_data.json
python manage.py dumpdata nome_app.Model --indent 4
Exporta dados do banco para JSON/XML.
loaddata
```

```bash 
python manage.py loaddata backup.json
python manage.py loaddata fixtures/initial_data.json
Importa dados de fixtures para o banco.
```