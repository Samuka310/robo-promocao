# Como usar o Robô Caça-Promoção

O robô **já está rodando na nuvem** (GitHub), sozinho, a cada ~10 minutos, 24h. Seu PC pode ficar desligado.
Repositório: https://github.com/Samuka310/robo-promocao

## Os 3 lugares que importam
| Onde | Pra quê |
|---|---|
| 📱 **Telegram** | Onde chegam os avisos de promoção |
| 🖥 **Atalho "Painel Caça-Promoção"** (área de trabalho) | Ligar/desligar o robô e ver os resultados por componente |
| 📗 **config.xlsx** (esta pasta) | Escolher peças, preço máximo, lojas confiáveis e canais |

## Onde ele procura
- **Kabum**: busca direto na loja, incluindo o que a Terabyte vende dentro da Kabum.
- **Canais de promoção do Telegram**: Pichau (oficial), Promobit, Hardmob, Nerd Ofertas, Ofertas Gamer e Cuponomia. É onde aparecem as promoções relâmpago e os cupons.
- **Pelando**: bloqueia a nuvem do GitHub, então costuma não responder. O robô pula e segue.

## Quando ele avisa
Quando acha **exatamente a peça certa**, de **loja confiável**, e o preço está:
- **no seu preço máximo ou abaixo**, **ou**
- **10% ou mais abaixo do preço normal** (ele aprende o normal depois de 3 dias rodando).

Não repete o mesmo aviso, a menos que o preço caia mais.

---

## Configuração (só uma vez)

### A) Aviso no Telegram
1. No Telegram, procure **@BotFather** (selo azul ✔) → mande `/newbot` → escolha um nome (ex.: `Caça Promo PC`) e um usuário terminado em `bot` (ex.: `cacapromo_samuka_bot`).
2. Ele te dá um **token**. Copie, mas **não mande pra ninguém**.
3. No PC, clique com o botão direito em **configurar_telegram.ps1** (nesta pasta) → **Executar com o PowerShell**.
   Ou rode este comando no PowerShell:
   `powershell -ExecutionPolicy Bypass -File "C:\Users\Pax Primavera\Desktop\Robo Promocao PC\configurar_telegram.ps1"`
4. Cole o token (ele não aparece enquanto você digita), aperte Enter e mande um "oi" pro seu robô no Telegram quando pedir.
5. Chega uma mensagem de teste no Telegram. Pronto!
6. Dica: no chat do robô → nome dele → **Notificações** → escolha um **som diferente**.

### B) Chave do Painel
O painel precisa de uma chave pra mexer no robô. Ela fica salva só no seu PC.
1. Abra: https://github.com/settings/personal-access-tokens/new
2. **Token name:** `painel-promocao` · **Expiration:** escolha 1 ano.
3. **Repository access:** *Only select repositories* → `robo-promocao`.
4. **Permissions → Repository permissions:**
   - **Actions:** Read and write
   - **Contents:** Read-only
5. **Generate token**, depois copie (começa com `github_pat_`).
6. Abra o atalho **Painel Caça-Promoção** → **⚙ Configurar**:
   - Repositório: `Samuka310/robo-promocao`
   - Chave: cole o token
   - **Salvar e conectar**.

---

## Dia a dia

### Painel
- **🔌 Controle:** botão grande pra **ligar/desligar**, "Rodar agora", última varredura e execuções recentes.
- **📊 Resultados:** abas **Placa de vídeo / Memória RAM / SSD**. Cada peça mostra o menor preço agora, o preço normal, o seu preço máximo, um gráfico dos últimos dias e a lista de ofertas com o botão "Abrir".
- **🔔 Avisos enviados:** tudo que foi mandado pro Telegram.
- O painel se atualiza sozinho a cada 1 minuto.

### Mudar peças, preços, lojas ou canais
1. Edite o **config.xlsx** (a aba *Ajuda* explica tudo) e salve.
2. Suba pro GitHub: https://github.com/Samuka310/robo-promocao → **Add file** → **Upload files** → arraste o `config.xlsx` → **Commit changes**.
3. Ou me peça que eu subo pra você.

### Depois que comprar uma peça
Na planilha, mude **Ativo** dessa peça para **Não** e suba de novo.

## Bom saber
- O GitHub às vezes atrasa alguns minutos. De madrugada costuma ser pontual.
- **O robô só avisa. Antes de comprar, confira o vendedor e o preço final no carrinho.**
- Os preços estão altos (memória ficou cara no mundo todo). Os preços máximos da planilha estão logo abaixo dos menores preços de hoje, então só vai avisar coisa boa de verdade.
