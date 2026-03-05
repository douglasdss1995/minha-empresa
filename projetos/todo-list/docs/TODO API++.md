# Planejamento: Sistema To-Do List

## Enunciado

Você foi contratado para desenvolver a API de um sistema de gerenciamento de tarefas corporativo.
O sistema funciona como um board compartilhado, onde qualquer pessoa pode criar, visualizar e
gerenciar tarefas sem necessidade de autenticação.

A **API** deve ser desenvolvida com Django REST Framework e testada via Postman.

### O que o sistema deve fazer

- Gerenciar usuários simples (nome e email), que serão os responsáveis pelas tarefas.
- Permitir criar, listar, editar e excluir tarefas.
- Cada tarefa deve ter título, descrição, prazo, prioridade e status.
- Uma tarefa pode ser atribuída a um usuário.
- Uma tarefa pode ter subtarefas, que seguem as mesmas regras da tarefa pai.
- Uma tarefa pode receber uma ou mais tags para categorização.
- O sistema deve permitir gerenciar as tags separadamente.

### O que o sistema não faz

- Não há autenticação ou controle de acesso.
- Não há notificações ou envio de e-mail.
- Não há histórico de alterações.

---

## Modelo de Dados

### Modelo Base `BaseModel`

Utilizado como base para todas as tabelas

| Campo         | Tipo         | Restrições                    |
| ------------- | ------------ | ----------------------------- |
| `id`          | integer (PK) | auto, gerado pelo Django      |
| `created_at`  | timestamp    | preenchido automaticamente    |
| `modified_at` | timestamp    | preenchido automaticamente    |
| `active`      | boolean      | obrigatório, **default**=True |

### Tabela: `User`

Representa os membros do board. Não tem relação com o sistema de autenticação do Django.

| Campo   | Tipo         | Restrições               |
| ------- | ------------ | ------------------------ |
| `id`    | integer (PK) | auto, gerado pelo Django |
| `name`  | varchar(150) | obrigatório              |
| `email` | varchar(254) | obrigatório, único       |

**Por que essa tabela existe?**
Para ensinar ForeignKey sem a complexidade do sistema de auth do Django.
Quando o aluno chegar no módulo de autenticação, o conceito já estará internalizado.

---

### Tabela: `Tag`

Rótulos livres para categorizar tarefas. Ex: "backend", "urgente", "bug".

| Campo  | Tipo         | Restrições         |
| ------ | ------------ | ------------------ |
| `id`   | integer (PK) | auto               |
| `name` | varchar(50)  | obrigatório, único |

**Por que essa tabela existe?**
Para ensinar relacionamento ManyToMany. Uma task pode ter várias tags, e uma tag pode
pertencer a várias tasks.

---

### Tabela: `Task`

O núcleo do sistema. Representa uma tarefa do board.

| Campo         | Tipo         | Restrições                                   |
| ------------- | ------------ | -------------------------------------------- |
| `id`          | integer (PK) | auto                                         |
| `title`       | varchar(200) | obrigatório                                  |
| `description` | text         | opcional                                     |
| `status`      | varchar(20)  | choices: `todo`, `in_progress`, `done`       |
| `priority`    | varchar(20)  | choices: `low`, `medium`, `high`, `critical` |
| `due_date`    | date         | opcional                                     |
| `assigned_to` | FK -> User   | opcional, SET_NULL ao deletar usuário        |
| `parent_task` | FK -> Task   | opcional, CASCADE ao deletar tarefa pai      |

**Por que `parent_task` aponta para a própria tabela?**
Isso é uma self-referential ForeignKey. Uma subtarefa é uma Task que aponta para outra Task.

**Por que `SET_NULL` em `assigned_to`?**
Se o usuário for deletado, a tarefa não deve ser deletada junto. Ela fica sem responsável,
mas continua existindo. Isso reflete o comportamento esperado em sistemas reais.

**Por que `CASCADE` em `parent_task`?**
Se a tarefa pai for deletada, as subtarefas perdem o contexto e devem ser deletadas junto.
Essa é uma decisão de negócio, não técnica. O aluno precisa aprender a questionar isso.

---

### Tabela: `TaskTag` (tabela intermediária)

Gerada automaticamente pelo Django quando se usa `ManyToManyField`.
Pode ser explicitada com `through` caso queira adicionar campos extras no futuro,
como `added_at` ou `added_by`.

| Campo     | Tipo         | Restrições |
| --------- | ------------ | ---------- |
| `id`      | integer (PK) | auto       |
| `task_id` | FK -> Task   | CASCADE    |
| `tag_id`  | FK -> Tag    | CASCADE    |

**Decisão pedagógica:**
Mostrar essa tabela explicitamente para o aluno, mesmo que o Django a crie automaticamente.
O objetivo é que ele entenda o que acontece por baixo do `ManyToManyField`.

---

## Diagrama de Relacionamentos

```
User
 |
 | (0..1) assigned_to
 |
Task ----< TaskTag >---- Tag
 |
 | (0..1) parent_task
 |
Task (subtarefa)
```

- Um `User` pode ter zero ou muitas `Tasks` atribuídas a ele.
- Uma `Task` pode ter zero ou uma `Task` pai (subtarefa).
- Uma `Task` pode ter zero ou muitas `Tags`.
- Uma `Tag` pode estar em zero ou muitas `Tasks`.

---

## Endpoints esperados (visão geral)

Esta seção serve para o aluno ter clareza do que a API deve expor antes de codar.

| Método | Rota                        | Descrição                       |
| ------ | --------------------------- | ------------------------------- |
| GET    | `/api/users/`               | Listar usuários                 |
| POST   | `/api/users/`               | Criar usuário                   |
| GET    | `/api/users/{id}/`          | Detalhar usuário                |
| PUT    | `/api/users/{id}/`          | Atualizar usuário               |
| DELETE | `/api/users/{id}/`          | Deletar usuário                 |
| GET    | `/api/tags/`                | Listar tags                     |
| POST   | `/api/tags/`                | Criar tag                       |
| GET    | `/api/tags/{id}/`           | Detalhar tag                    |
| PUT    | `/api/tags/{id}/`           | Atualizar tag                   |
| DELETE | `/api/tags/{id}/`           | Dekistar tarefas                  |
| POST   | `/api/tasks/`               | Criar tarefa                    |
| GET    | `/api/tasks/{id}/`          | Detalhar tarefa                 |
| PUT    | `/api/tasks/{id}/`          | Atualizar tarefa                |
| DELETE | `/api/tasks/{id}/`          | Deletar tarefa                  |
| GET    | `/api/tasks/{id}/subtasks/` | Listar subtarefas de uma tarefa |

---

## Anotações

O endpoint `/api/tasks/{id}/subtasks/` é um endpoint customizado, retornando uma lista de subtarefas da tarefa atual

---

## Autoavaliação

Use esta seção para revisar seu próprio projeto antes de considerar a entrega completa.
Para cada item, marque: **Sim**, **Parcialmente** ou **Não**.
Seja honesto. O objetivo não é ter tudo como "Sim", mas entender o que ainda precisa melhorar.

---

### 1. Models

| #   | Critério                                                                                               |
| --- | ------------------------------------------------------------------------------------------------------ |
| 1.1 | O `BaseModel` foi criado como model abstrato (`abstract = True` no Meta)                               |
| 1.2 | Os models `User`, `Tag` e `Task` herdam de `BaseModel`                                                 |
| 1.3 | O model `Task` possui `ForeignKey` para `User` com `on_delete=SET_NULL` e `null=True`                  |
| 1.4 | O model `Task` possui `ForeignKey` para si mesmo (`parent_task`) com `on_delete=CASCADE` e `null=True` |
| 1.5 | O model `Task` possui `ManyToManyField` para `Tag`                                                     |
| 1.6 | Os campos `status` e `priority` usam `choices` com valores em inglês                                   |
| 1.7 | As migrations foram geradas e aplicadas sem erros                                                      |
| 1.8 | Nenhum campo de `BaseModel` foi repetido manualmente nos outros models                                 |

---

### 2. Serializers

| #   | Critério                                                                                  |
| --- | ----------------------------------------------------------------------------------------- |
| 2.1 | Existe um serializer para cada model: `UserSerializer`, `TagSerializer`, `TaskSerializer` |
| 2.2 | O `TaskSerializer` exibe o nome das tags, não apenas os IDs                               |
| 2.3 | O `TaskSerializer` exibe o nome do usuário atribuído, não apenas o ID                     |
| 2.4 | Os campos `created_at` e `modified_at` são somente leitura (`read_only=True`)             |
| 2.5 | O serializer valida os dados obrigatórios: título da task, nome e email do usuário        |

---

### 3. Views e URLs

| #   | Critério                                                                                 |
| --- | ---------------------------------------------------------------------------------------- |
| 3.1 | Cada recurso (`users`, `tags`, `tasks`) possui um `ViewSet` registrado no router         |
| 3.2 | As URLs seguem o padrão `/api/{recurso}/` e `/api/{recurso}/{id}/`                       |
| 3.3 | O endpoint `/api/tasks/{id}/subtasks/` foi implementado como `@action` no ViewSet        |
| 3.4 | O endpoint de subtarefas retorna apenas as tasks com `parent_task` igual ao ID informado |
| 3.5 | Ao acessar `/api/tasks/{id}/` com um ID inexistente, a API retorna status `404`          |

---

### 4. Testes via Postman

| #   | Critério                                                                                                                        |
| --- | ------------------------------------------------------------------------------------------------------------------------------- |
| 4.1 | A collection contém requisições para todos os endpoints da tabela acima                                                         |
| 4.2 | Existe uma requisição `POST /api/users/` com body válido que retorna status `201`                                               |
| 4.3 | Existe uma requisição `POST /api/tasks/` criando uma task com tag e usuário atribuído                                           |
| 4.4 | Existe uma requisição `POST /api/tasks/` criando uma subtarefa (com `parent_task` preenchido)                                   |
| 4.5 | Existe uma requisição `GET /api/tasks/{id}/subtasks/` que retorna as subtarefas corretamente                                    |
| 4.6 | Existe uma requisição `PATCH /api/tasks/{id}/` atualizando apenas o campo `status`                                              |
| 4.7 | Existe uma requisição `DELETE /api/users/{id}/` seguida de verificação de que as tasks continuam com `assigned_to` nulo         |
| 4.8 | Existe uma requisição `DELETE /api/tasks/{id}/` para uma tarefa pai seguida de verificação de que as subtarefas foram deletadas |

---

### 5. Qualidade do código

| #   | Critério                                                                            |
| --- | ----------------------------------------------------------------------------------- |
| 5.1 | Todos os nomes de variáveis, funções, classes e campos estão em inglês              |
| 5.2 | Nenhum bloco de código morto ou comentado foi deixado no projeto                    |
| 5.3 | Os apps estão organizados de forma que cada um tem uma responsabilidade clara       |
| 5.4 | Nenhuma lógica de negócio foi colocada diretamente na view                          |
| 5.5 | O projeto roda com `python manage.py runserver` sem erros após um `git clone` limpo |

---

## Perguntas conceituais

Estas perguntas não têm resposta no código. Elas avaliam se você entendeu o que construiu.
Escreva as respostas com suas próprias palavras, sem consultar o material.

1. Por que `TaskTag` existe? O que aconteceria se tentássemos guardar as tags dentro da tabela `Task`?
2. O que acontece no banco quando deletamos um `User` que tem tarefas atribuídas?
3. O que é uma self-referential ForeignKey? Dê um exemplo de outro sistema onde isso faria sentido.
4. Por que `due_date` é do tipo `date` e não `datetime`?
5. O que acontece com as subtarefas se a tarefa pai for deletada? Esse comportamento faz sentido para o negócio?
6. Uma subtarefa pode ter subtarefas no modelo atual? O que isso implica?
7. Qual a diferença entre `PUT` e `PATCH`? Quando você usaria cada um?

---

## Repositório Git

- O projeto deve está armazenado em um repositório no github
- Ao final da prova o link do projeto deve ser postado como atividade no Google Classroom

---

## Critérios de avaliação

| Critério                              | Ponto(s)        |
| ------------------------------------- | --------------- |
| Models e relacionamentos              | 3 pontos        |
| Endpoints funcionando (CRUD Completo) | 3 pontos        |
| Qualidade de código                   | 2 pontos        |
| Apresentação ao vivo do Postman       | 2 pontos        |
| Django Filters                        | 1 ponto (extra) |
| Endpoint customizado para subtarefas  | 1 ponto (extra) |

- **Nota máxima 10 pontos**, o ponto extra servirá como adicional caso o aluno não atinga a nota máxima
