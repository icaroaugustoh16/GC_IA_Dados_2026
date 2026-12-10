# Lembrete diário de atividades do curso (n8n)

## O problema

No curso da Geração Caldeira as atividades chegam em paralelo: exercícios de aula, desafios em grupo, projetos e dojos, cada um com um prazo diferente. A única forma de ver os prazos é entrar no Sistema Geração Caldeira e conferir a lista manualmente. Na prática, eu só lembrava de olhar quando já era tarde: no dia 10/12/2026, quatro atividades estavam marcadas como **Atrasada** no sistema.

## A solução

Uma automação no n8n que, **todo dia às 7h**, confere minhas atividades e me manda um e-mail com tudo o que está atrasado ou vence nos próximos 3 dias, em ordem de urgência. Se não houver nada pendente nesse período, nenhum e-mail é enviado, para o lembrete não virar spam.

![Fluxo no n8n](print_fluxo_n8n.png)

## Como o fluxo funciona

| # | Nó | Tipo | O que faz |
|---|---|---|---|
| 1 | Todo dia às 7h | Schedule Trigger | Dispara o fluxo diariamente às 7h (fuso America/Sao_Paulo) |
| 2 | Ler atividades | Data Table | Lê todas as linhas da tabela `atividades_curso` |
| 3 | Filtrar prazos e montar e-mail | Code (JavaScript) | Mantém só as não concluídas com prazo vencido ou em até 3 dias, ordena pela urgência e monta o e-mail em HTML. Se não sobrar nenhuma, encerra o fluxo |
| 4 | Enviar e-mail | Send Email (SMTP do Gmail) | Envia o resumo para o meu e-mail |

### Onde ficam as atividades

As atividades ficam na Data Table **`atividades_curso`** do próprio n8n, com três colunas:

| Coluna | Tipo | Exemplo |
|---|---|---|
| `titulo` | texto | CRUD Python - A Cidadela de Westeros |
| `prazo` | data | 03/12/2026 |
| `concluida` | verdadeiro/falso | falso |

Quando sai uma atividade nova, eu adiciono uma linha. Quando entrego, marco `concluida`. Não é preciso mexer no fluxo.

### Regras do lembrete

| Situação da atividade | Entra no e-mail? | Como aparece |
|---|---|---|
| Concluída | Não | |
| Prazo já passou | Sim | "Atrasada há N dias", em vermelho |
| Vence hoje | Sim | "Vence hoje", em laranja |
| Vence em 1 a 3 dias | Sim | "Vence em N dias", em amarelo |
| Vence em mais de 3 dias | Não | |

## Validação

- **Lógica:** o código do nó Code foi testado fora do n8n em quatro cenários: as atividades reais (4 atrasadas), a janela de 3 dias (hoje, amanhã e daqui a 3 dias entram; daqui a 5 dias e concluídas ficam de fora), lista sem pendências e lista vazia (nos dois últimos o fluxo para e nenhum e-mail sai).
- **Execução real:** em 10/12/2026 às 9h41 o fluxo rodou em produção no n8n do curso pelo próprio agendamento (execução 21423, status `success`). Ele leu as 12 atividades da tabela, filtrou as 4 atrasadas e o Gmail aceitou o envio (`250 2.0.0 OK`). Depois do teste, o horário foi ajustado para 7h.
- **Produção:** o fluxo está publicado (status **Published**) no n8n, agendado para todo dia às 7h.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `lembrete_atividades.json` | Código completo do fluxo exportado do n8n |
| `print_fluxo_n8n.png` | Print do fluxo no editor do n8n |

## Como importar e usar

1. No n8n, crie a Data Table `atividades_curso` com as colunas `titulo` (texto), `prazo` (data) e `concluida` (booleano).
2. Crie uma credencial **SMTP** com o Gmail: host `smtp.gmail.com`, porta `465`, SSL ligado, usuário = seu Gmail, senha = uma [senha de app do Google](https://myaccount.google.com/apppasswords).
3. Importe `lembrete_atividades.json` (menu **⋯ → Import from File**).
4. No nó **Ler atividades**, selecione a sua Data Table. No nó **Enviar e-mail**, selecione a credencial e troque `seu-email@gmail.com` pelo seu e-mail.
5. Ative o fluxo.

A senha do e-mail fica guardada na credencial do n8n e não aparece no JSON exportado.
