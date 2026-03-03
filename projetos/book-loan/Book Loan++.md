# Planejamento: Sistema de Gerenciamento de Biblioteca - FPFTech

## Enunciado

Você foi contratado para desenvolver a API de um sistema de gerenciamento de acervo de biblioteca.
O sistema permite controlar livros, autores, membros, empréstimos, reservas e multas por atraso.

A API deve ser desenvolvida com Django REST Framework e testada via Postman.
Não há autenticação. Qualquer pessoa pode acessar e operar todos os endpoints.

### O que o sistema deve fazer

- Gerenciar autores com nome, biografia e data de nascimento.
- Gerenciar livros com título, ISBN, gênero, ano de publicação e número de cópias.
- Controlar a disponibilidade de cada livro com base nos empréstimos ativos.
- Gerenciar membros da biblioteca (nome, email, telefone).
- Registrar empréstimos com data de retirada, prazo de devolução e data de devolução efetiva.
- Registrar reservas de livros indisponíveis, com controle de status.
- Calcular e registrar multas para empréstimos devolvidos com atraso.
- Expor relatórios sobre o estado do acervo e dos membros.
- Permitir filtros nos endpoints de listagem via Django Filters.

### O que o sistema não faz

- Não há autenticação ou controle de acesso.
- Não há envio de notificações ou e-mails.
- Não há integração com sistemas externos.
- Multas não são calculadas automaticamente ao vencer o prazo.
  Elas são registradas manualmente quando o livro é devolvido com atraso.

### Aviso importante

Alguns endpoints deste sistema exigem lógica além do CRUD básico.
Por exemplo: ao registrar um empréstimo, o sistema deve verificar se há cópias disponíveis
e decrementar o contador. Ao devolver um livro, o sistema deve incrementar o contador e
verificar se há atraso para gerar a multa. Isso é intencional e faz parte do aprendizado.

---

## Modelo de Dados

### Model Base: `BaseModel`

Classe abstrata herdada por todos os models do projeto.

| Campo         | Tipo         | Restrições                                  |
| ------------- | ------------ | ------------------------------------------- |
| `id`          | integer (PK) | auto, gerado pelo Django                    |
| `created_at`  | timestamp    | preenchido automaticamente na criação       |
| `modified_at` | timestamp    | atualizado automaticamente a cada alteração |
| `active`      | boolean      | padrão `true`, usado para exclusão lógica   |

> `BaseModel` é abstrato. Ele não gera tabela no banco.
> Cada model que herdar dele receberá esses campos automaticamente.

---

### Tabela: `Author`

Representa os autores dos livros do acervo.

| Campo        | Tipo         | Restrições  |
| ------------ | ------------ | ----------- |
| `name`       | varchar(200) | obrigatório |
| `bio`        | text         | opcional    |
| `birth_date` | date         | opcional    |

> Os campos `id`, `created_at`, `modified_at` e `active` são herdados de `BaseModel`.

---

### Tabela: `Book`

Representa os livros do acervo. Um livro pode ter múltiplas cópias físicas.

| Campo              | Tipo         | Restrições            |
| ------------------ | ------------ | --------------------- |
| `title`            | varchar(300) | obrigatório           |
| `isbn`             | varchar(13)  | obrigatório, único    |
| `author`           | FK -> Author | obrigatório, PROTECT  |
| `genre`            | varchar(100) | opcional              |
| `published_year`   | integer      | opcional              |
| `total_copies`     | integer      | obrigatório, mínimo 1 |
| `available_copies` | integer      | obrigatório, mínimo 0 |

> Os campos `id`, `created_at`, `modified_at` e `active` são herdados de `BaseModel`.

**Por que `PROTECT` em `author`?**
Se um autor tiver livros cadastrados, ele não pode ser deletado.
Isso evita livros sem autor no banco. O bibliotecário precisa remover os livros primeiro.
É diferente do `CASCADE` (deleta tudo junto) e do `SET_NULL` (deixa o campo vazio).

**Por que `available_copies` é um campo e não calculado na hora?**
Calcular disponibilidade consultando todos os empréstimos ativos a cada requisição
é custoso em acervos grandes. Manter o contador atualizado é mais eficiente.
A contrapartida é que a atualização precisa acontecer em dois momentos:
ao registrar um empréstimo (decrementa) e ao registrar a devolução (incrementa).

---

### Tabela: `Member`

Representa os usuários da biblioteca. Não tem relação com o sistema de auth do Django.

| Campo   | Tipo         | Restrições         |
| ------- | ------------ | ------------------ |
| `name`  | varchar(200) | obrigatório        |
| `email` | varchar(254) | obrigatório, único |
| `phone` | varchar(20)  | opcional           |

> Os campos `id`, `created_at`, `modified_at` e `active` são herdados de `BaseModel`.

---

### Tabela: `Loan`

Registra os empréstimos de livros para membros.

| Campo         | Tipo         | Restrições                               |
| ------------- | ------------ | ---------------------------------------- |
| `book`        | FK -> Book   | obrigatório, PROTECT                     |
| `member`      | FK -> Member | obrigatório, PROTECT                     |
| `loan_date`   | date         | obrigatório, preenchido automaticamente  |
| `due_date`    | date         | obrigatório                              |
| `return_date` | date         | opcional, preenchido ao devolver         |
| `status`      | varchar(20)  | choices: `active`, `returned`, `overdue` |

> Os campos `id`, `created_at`, `modified_at` e `active` são herdados de `BaseModel`.

**Regra de negócio: criação de empréstimo**
Antes de registrar um empréstimo, o sistema deve verificar se `available_copies > 0`.
Se não houver cópias disponíveis, a API deve retornar erro `400` com mensagem clara.
Ao registrar com sucesso, `available_copies` deve ser decrementado em 1.

**Regra de negócio: devolução**
A devolução é feita via `PATCH` no empréstimo, preenchendo `return_date`.
O sistema deve atualizar o `status` para `returned` e incrementar `available_copies` em 1.
Se `return_date > due_date`, o status deve ser `overdue` e uma multa deve ser gerada.

**Por que `PROTECT` em `book` e `member`?**
Um empréstimo é um registro histórico. Deletar o livro ou o membro não deve apagar
o histórico de empréstimos. O correto é usar exclusão lógica via campo `active`.

---

### Tabela: `Reservation`

Registra reservas de livros indisponíveis.

| Campo              | Tipo         | Restrições                                   |
| ------------------ | ------------ | -------------------------------------------- |
| `book`             | FK -> Book   | obrigatório, PROTECT                         |
| `member`           | FK -> Member | obrigatório, PROTECT                         |
| `reservation_date` | date         | obrigatório, preenchido automaticamente      |
| `status`           | varchar(20)  | choices: `pending`, `fulfilled`, `cancelled` |

> Os campos `id`, `created_at`, `modified_at` e `active` são herdados de `BaseModel`.

**Regra de negócio: criação de reserva**
Uma reserva deve ser criada apenas se `available_copies == 0`.
Se o livro estiver disponível, a API deve sugerir o empréstimo direto, não a reserva.

---

### Tabela: `Fine`

Registra multas geradas por atrasos na devolução.

| Campo       | Tipo          | Restrições                               |
| ----------- | ------------- | ---------------------------------------- |
| `loan`      | FK -> Loan    | obrigatório, PROTECT                     |
| `member`    | FK -> Member  | obrigatório, PROTECT                     |
| `amount`    | decimal(10,2) | obrigatório, calculado automaticamente   |
| `paid`      | boolean       | padrão `false`                           |
| `paid_date` | date          | opcional, preenchido ao marcar como paga |

> Os campos `id`, `created_at`, `modified_at` e `active` são herdados de `BaseModel`.

**Como calcular o valor da multa?**
`amount = (return_date - due_date).days * valor_por_dia`
O valor por dia pode ser uma constante definida no projeto (ex: R$ 2,00 por dia).
Esse cálculo deve acontecer automaticamente quando o empréstimo for marcado como `overdue`.

---

## Diagrama de Relacionamentos

```
Author
  |
  | (1) author
  |
Book <---- Loan ----> Member
  |           |           |
  |           |           |
  |         Fine <--------+
  |
  +-------> Reservation -> Member
```

- Um `Author` pode ter zero ou muitos `Books`. Não pode ser deletado se tiver livros.
- Um `Book` pode ter zero ou muitos `Loans` e zero ou muitas `Reservations`.
- Um `Member` pode ter zero ou muitos `Loans`, zero ou muitas `Reservations` e zero ou muitas `Fines`.
- Um `Loan` pode ter zero ou uma `Fine`.

---

## Endpoints esperados

### Authors

| Método | Rota                 | Descrição                                |
| ------ | -------------------- | ---------------------------------------- |
| GET    | `/api/authors/`      | Listar todos os autores                  |
| POST   | `/api/authors/`      | Criar um novo autor                      |
| GET    | `/api/authors/{id}/` | Retornar os dados de um autor específico |
| PUT    | `/api/authors/{id}/` | Atualizar todos os campos de um autor    |
| PATCH  | `/api/authors/{id}/` | Atualizar parcialmente um autor          |
| DELETE | `/api/authors/{id}/` | Deletar um autor                         |

### Books

| Método | Rota               | Descrição                                |
| ------ | ------------------ | ---------------------------------------- |
| GET    | `/api/books/`      | Listar todos os livros                   |
| POST   | `/api/books/`      | Criar um novo livro                      |
| GET    | `/api/books/{id}/` | Retornar os dados de um livro específico |
| PUT    | `/api/books/{id}/` | Atualizar todos os campos de um livro    |
| PATCH  | `/api/books/{id}/` | Atualizar parcialmente um livro          |
| DELETE | `/api/books/{id}/` | Deletar um livro                         |

### Members

| Método | Rota                 | Descrição                                 |
| ------ | -------------------- | ----------------------------------------- |
| GET    | `/api/members/`      | Listar todos os membros                   |
| POST   | `/api/members/`      | Criar um novo membro                      |
| GET    | `/api/members/{id}/` | Retornar os dados de um membro específico |
| PUT    | `/api/members/{id}/` | Atualizar todos os campos de um membro    |
| PATCH  | `/api/members/{id}/` | Atualizar parcialmente um membro          |
| DELETE | `/api/members/{id}/` | Deletar um membro                         |

### Loans

| Método | Rota                  | Descrição                                     |
| ------ | --------------------- | --------------------------------------------- |
| GET    | `/api/loans/`         | Listar todos os empréstimos                   |
| POST   | `/api/loans/`         | Registrar um novo empréstimo                  |
| GET    | `/api/loans/{id}/`    | Retornar os dados de um empréstimo específico |
| PATCH  | `/api/loans/{id}/`    | Registrar devolução (preencher `return_date`) |
| GET    | `/api/loans/history/` | Histórico completo com filtro por período     |

> O endpoint `/api/loans/history/` é uma action customizada.
> Aceita os parâmetros `start_date` e `end_date` via query string.
> Ex: `/api/loans/history/?start_date=2024-01-01&end_date=2024-03-31`

### Reservations

| Método | Rota                      | Descrição                                   |
| ------ | ------------------------- | ------------------------------------------- |
| GET    | `/api/reservations/`      | Listar todas as reservas                    |
| POST   | `/api/reservations/`      | Criar uma nova reserva                      |
| GET    | `/api/reservations/{id}/` | Retornar os dados de uma reserva específica |
| PATCH  | `/api/reservations/{id}/` | Atualizar status da reserva                 |
| DELETE | `/api/reservations/{id}/` | Cancelar uma reserva                        |

### Fines

| Método | Rota               | Descrição                                 |
| ------ | ------------------ | ----------------------------------------- |
| GET    | `/api/fines/`      | Listar todas as multas                    |
| GET    | `/api/fines/{id}/` | Retornar os dados de uma multa específica |
| PATCH  | `/api/fines/{id}/` | Marcar multa como paga                    |

> Multas não são criadas manualmente. Elas são geradas automaticamente
> quando um empréstimo é devolvido com atraso.

### Reports (pontos extras)

| Método | Rota                                | Descrição                                       |
| ------ | ----------------------------------- | ----------------------------------------------- |
| GET    | `/api/reports/loans/history/`       | Histórico de empréstimos com filtro por período |
| GET    | `/api/reports/books/availability/`  | Livros disponíveis vs indisponíveis             |
| GET    | `/api/reports/books/most-borrowed/` | Ranking de livros mais emprestados              |
| GET    | `/api/reports/fines/pending/`       | Multas pendentes agrupadas por membro           |

---

## Critérios de Avaliação

A nota final deste projeto é composta pelos critérios abaixo, totalizando 10 pontos.
Relatórios são pontos extras, podendo elevar a nota acima de 10.

| Critério                          | Pontos |
| --------------------------------- | ------ |
| CRUD de Authors                   | 0,5    |
| CRUD de Books                     | 0,5    |
| CRUD de Members                   | 0,5    |
| CRUD de Loans + regras de negócio | 2,0    |
| CRUD de Reservations + regras     | 1,0    |
| CRUD de Fines                     | 0,5    |
| Django Filters nos endpoints      | 0,5    |
| Qualidade de código               | 2,0    |
| Apresentação ao vivo (Postman)    | 2,0    |
| **Total**                         | **10** |

### Pontos extras: Relatórios

| Relatório                            | Pontos extras |
| ------------------------------------ | ------------- |
| Histórico de empréstimos por período | +0,5          |
| Livros disponíveis vs indisponíveis  | +0,5          |
| Livros mais emprestados              | +0,5          |
| Multas pendentes por membro          | +0,5          |
| **Total possível de extras**         | **+2,0**      |

---

## Autoavaliação

Para cada item, marque: **Sim**, **Parcialmente** ou **Não**.
Seja honesto. O objetivo não é ter tudo como "Sim", mas entender o que ainda precisa melhorar.

---

### 1. Models

| #    | Critério                                                                                                    |
| ---- | ----------------------------------------------------------------------------------------------------------- |
| 1.1  | O `BaseModel` foi criado como model abstrato (`abstract = True` no Meta)                                    |
| 1.2  | Todos os models herdam de `BaseModel`                                                                       |
| 1.3  | O model `Book` possui os campos `total_copies` e `available_copies` como inteiros com valor mínimo definido |
| 1.4  | O model `Loan` possui `status` com choices: `active`, `returned`, `overdue`                                 |
| 1.5  | O model `Reservation` possui `status` com choices: `pending`, `fulfilled`, `cancelled`                      |
| 1.6  | O model `Fine` possui o campo `amount` como `DecimalField` e `paid` como `BooleanField`                     |
| 1.7  | O relacionamento `Book -> Author` usa `on_delete=PROTECT`                                                   |
| 1.8  | O relacionamento `Loan -> Book` e `Loan -> Member` usa `on_delete=PROTECT`                                  |
| 1.9  | As migrations foram geradas e aplicadas sem erros                                                           |
| 1.10 | Nenhum campo de `BaseModel` foi repetido manualmente nos outros models                                      |

---

### 2. Serializers

| #   | Critério                                                                                   |
| --- | ------------------------------------------------------------------------------------------ |
| 2.1 | Existe um serializer para cada model                                                       |
| 2.2 | O `LoanSerializer` exibe o título do livro e o nome do membro, não apenas os IDs           |
| 2.3 | O `FineSerializer` exibe informações do empréstimo relacionado                             |
| 2.4 | Os campos `created_at`, `modified_at` e `loan_date` são somente leitura (`read_only=True`) |
| 2.5 | O `BookSerializer` exibe o nome do autor, não apenas o ID                                  |

---

### 3. Views, URLs e Regras de Negócio

| #   | Critério                                                                                                          |
| --- | ----------------------------------------------------------------------------------------------------------------- |
| 3.1 | Cada recurso possui um `ViewSet` registrado no router                                                             |
| 3.2 | Ao criar um empréstimo, o sistema verifica se `available_copies > 0` e retorna `400` se não houver cópias         |
| 3.3 | Ao criar um empréstimo com sucesso, `available_copies` é decrementado em 1                                        |
| 3.4 | Ao registrar a devolução via `PATCH`, `available_copies` é incrementado em 1                                      |
| 3.5 | Se a devolução tiver atraso, o status é atualizado para `overdue` e uma `Fine` é criada automaticamente           |
| 3.6 | Ao criar uma reserva, o sistema verifica se `available_copies == 0` e retorna `400` se o livro estiver disponível |
| 3.7 | O endpoint de multas não permite criação manual via `POST`                                                        |
| 3.8 | Ao acessar qualquer endpoint com um ID inexistente, a API retorna status `404`                                    |

---

### 4. Django Filters

| #   | Critério                                                                |
| --- | ----------------------------------------------------------------------- |
| 4.1 | O endpoint `/api/books/` permite filtrar por `author` e `genre`         |
| 4.2 | O endpoint `/api/loans/` permite filtrar por `status` e `member`        |
| 4.3 | O endpoint `/api/fines/` permite filtrar por `paid` e `member`          |
| 4.4 | O endpoint `/api/reservations/` permite filtrar por `status` e `member` |

---

### 5. Testes via Postman

| #   | Critério                                                                                                                |
| --- | ----------------------------------------------------------------------------------------------------------------------- |
| 5.1 | A collection contém requisições para todos os endpoints da tabela acima                                                 |
| 5.2 | Existe uma requisição `POST /api/loans/` com livro disponível que retorna `201` e decrementa `available_copies`         |
| 5.3 | Existe uma requisição `POST /api/loans/` com livro sem cópias que retorna `400`                                         |
| 5.4 | Existe uma requisição `PATCH /api/loans/{id}/` registrando devolução sem atraso                                         |
| 5.5 | Existe uma requisição `PATCH /api/loans/{id}/` registrando devolução com atraso e verificação de que a multa foi criada |
| 5.6 | Existe uma requisição `POST /api/reservations/` com livro disponível que retorna `400`                                  |
| 5.7 | Existe uma requisição `DELETE /api/authors/{id}/` com autor que tem livros, verificando que retorna erro `400`          |
| 5.8 | Existe uma requisição `PATCH /api/fines/{id}/` marcando a multa como paga                                               |

---

### 6. Qualidade do código

| #   | Critério                                                                            |
| --- | ----------------------------------------------------------------------------------- |
| 6.1 | Todos os nomes de variáveis, funções, classes e campos estão em inglês              |
| 6.2 | Nenhum bloco de código morto ou comentado foi deixado no projeto                    |
| 6.3 | Nenhuma lógica de negócio foi colocada diretamente na view                          |
| 6.4 | As regras de negócio estão em uma camada de serviço separada (`services.py`)        |
| 6.5 | O projeto roda com `python manage.py runserver` sem erros após um `git clone` limpo |
| 6.6 | O `README.md` contém instruções claras de como instalar e rodar o projeto           |

---

### 7. Relatórios (autoavaliação dos extras)

| #   | Critério                                                                                    |
| --- | ------------------------------------------------------------------------------------------- |
| 7.1 | `/api/reports/loans/history/` retorna empréstimos filtrados por `start_date` e `end_date`   |
| 7.2 | `/api/reports/books/availability/` retorna livros separados por disponíveis e indisponíveis |
| 7.3 | `/api/reports/books/most-borrowed/` retorna livros ordenados por número de empréstimos      |
| 7.4 | `/api/reports/fines/pending/` retorna multas não pagas agrupadas por membro                 |

---

## Perguntas conceituais

Escreva as respostas com suas próprias palavras, sem consultar o material.

1. Por que `available_copies` é um campo persistido e não calculado dinamicamente a cada requisição?
2. O que acontece se dois usuários tentarem emprestar o último exemplar de um livro ao mesmo tempo? O sistema atual protege contra isso?
3. Por que os relacionamentos de `Loan` com `Book` e `Member` usam `PROTECT` e não `CASCADE`?
4. Por que multas não podem ser criadas manualmente via `POST`? Qual o risco de permitir isso?
5. O que é exclusão lógica? Como o campo `active` do `BaseModel` viabiliza isso?
6. O que acontece com as reservas quando um livro é devolvido? O sistema atual trata isso automaticamente?
7. Se um autor tiver 50 livros no sistema, o que acontece ao tentar deletá-lo? Como o `PROTECT` se comporta?
