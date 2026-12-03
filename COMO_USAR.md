# Como usar o Robô Caça-Promoção

## O que tem nesta pasta
| Arquivo | Pra que serve |
|---|---|
| **config.xlsx** | **A planilha que você mexe.** Peças, preço máximo, palavras e lojas confiáveis. A aba *Ajuda* explica cada coluna. |
| dados/alertas.csv | Tudo que o robô já te avisou (abre no Excel). Aparece depois do primeiro aviso. |
| dados/precos_por_dia.json | Menor preço de cada dia (o robô usa pra aprender o "preço normal"). Não mexa. |
| dados/vistos.json | O que já foi avisado, pra não repetir. Não mexa. |
| robo.py | O robô em si. |
| criar_planilha.py | Recria a planilha do zero, se você apagar. |
| .github/workflows/robo.yml | O "despertador" que faz o GitHub rodar o robô a cada 10 min. |

## Como ele decide avisar
Ele procura na **Kabum** (direto na loja) e no **Pelando** (onde o pessoal posta promoções e cupons).
Avisa no Telegram quando o produto é **exatamente a peça certa**, de **loja confiável**, e:
- está **no preço máximo ou abaixo**, **ou**
- está **10% ou mais abaixo do preço normal** (ele aprende o normal depois de 3 dias rodando).

🔥 = desconto muito bom (15% ou mais abaixo do normal) · ✅ = dentro do seu preço

> **Preços de hoje (03/12/2026), pra você ter noção:** RX 9060 XT 16GB custa a partir de ~R$ 4.300; RAM 8GB DDR4 a partir de ~R$ 450; RAM 16GB DDR4 a partir de ~R$ 940; SSD 500GB a partir de ~R$ 660. Memória está cara no mundo todo. Os preços máximos da planilha estão um pouco abaixo disso, então só vai avisar coisa boa de verdade.

---

## PASSO 1: Criar o robô no Telegram (5 min)
1. No celular, abra o Telegram e procure **@BotFather** (tem o selo azul ✔).
2. Mande `/newbot`.
3. Ele pede um nome: mande por exemplo `Caça Promo PC`.
4. Ele pede um usuário terminado em `bot`: por exemplo `cacapromo_seunome_bot`.
5. Ele te responde com um **token**, um código parecido com `123456789:AAH...xyz`. **Guarde. Não mande pra ninguém**, nem pra mim no chat (é a senha do robô).
6. Procure o seu robô novo no Telegram, abra e toque em **Iniciar** (ou mande "oi").
7. Agora pegue o seu **número de chat**: no navegador do PC, abra o endereço abaixo trocando `SEU_TOKEN` pelo token:
   `https://api.telegram.org/botSEU_TOKEN/getUpdates`
   Procure `"chat":{"id":` e anote o número que vem depois (ex.: `987654321`).
8. Dica: no chat do robô, toque no nome dele → **Notificações** → escolha um **som diferente**, pra saber na hora que é promoção.

👉 **Quando chegar aqui, me avise** (sem mandar o token) que eu te guio no resto.

## PASSO 2: Criar conta e repositório no GitHub
1. Crie conta grátis em **github.com**.
2. Clique em **+** (canto de cima) → **New repository**.
3. Nome: `robo-promocao`. Marque **Public** (precisa ser público pra ficar grátis e ilimitado; não vai nada pessoal, o token fica escondido no passo 3).
4. Clique em **Create repository**.
5. Na tela seguinte clique em **uploading an existing file**, e **arraste todos os arquivos e pastas desta pasta** (incluindo a pasta `.github` e a pasta `dados`). Clique em **Commit changes**.
   - Confira se aparece a pasta `.github/workflows/robo.yml` no repositório. Se não aparecer, me avise.

## PASSO 3: Guardar o token escondido (Secrets)
1. No repositório: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
2. Crie dois:
   - Nome `TELEGRAM_TOKEN` → valor: o token do BotFather.
   - Nome `TELEGRAM_CHAT_ID` → valor: o número de chat do passo 1.7.

## PASSO 4: Ligar e testar
1. Aba **Actions** → se pedir, clique em **I understand my workflows, go ahead and enable them**.
2. Clique em **Robo Caca-Promocao** → **Run workflow** → **Run workflow**.
3. Espere ~1 minuto, ele fica ✅ verde. Se estiver ❌ vermelho, clique nele e me mande o print do erro.
4. Pronto: a partir daí roda sozinho a cada ~10 minutos, 24h.

---

## Usando no dia a dia

### Mudar preço, pausar peça ou adicionar peça
1. Abra o `config.xlsx` aqui no PC e altere (ex.: Ativo = **Não** depois que comprar a placa).
2. Salve.
3. No GitHub: abra o repositório → **Add file** → **Upload files** → arraste o `config.xlsx` → **Commit changes**.
   O robô já usa a versão nova na próxima rodada.

### Ver o histórico de avisos
No GitHub, abra `dados/alertas.csv` (ou clique em **Download raw** e abra no Excel).

### Pausar tudo
Aba **Actions** → **Robo Caca-Promocao** → botão **⋯** → **Disable workflow**. Pra religar: **Enable workflow**.

## Bom saber
- O GitHub às vezes atrasa alguns minutos nos horários de pico. De madrugada costuma ser pontual.
- Pichau e Terabyte bloqueiam robôs. Mas as ofertas delas aparecem no Pelando, e a Terabyte também vende dentro da Kabum. Então essas lojas continuam cobertas.
- **O robô só avisa. Antes de comprar, confira o vendedor e o preço final no carrinho.**
- Se o GitHub mandar um e-mail dizendo que o workflow foi desativado por falta de atividade, é só religar na aba Actions.
