# Configura o aviso no Telegram: guarda o token e o seu chat escondidos no GitHub (Secrets)
# e manda uma mensagem de teste. O token não aparece na tela nem fica salvo no PC.
$ErrorActionPreference = "Stop"
$gh = "C:\Program Files\GitHub CLI\gh.exe"
$repo = "Samuka310/robo-promocao"

Write-Host ""
Write-Host "=== Configurar aviso no Telegram ===" -ForegroundColor Cyan
Write-Host "1) Cole o token que o @BotFather te deu (não aparece enquanto digita) e aperte Enter:"
$seguro = Read-Host -AsSecureString "Token"
$token = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($seguro)).Trim()

try { $eu = Invoke-RestMethod "https://api.telegram.org/bot$token/getMe" }
catch { Write-Host "Token inválido. Confira e rode de novo." -ForegroundColor Red; exit 1 }
Write-Host "Robô encontrado: @$($eu.result.username)" -ForegroundColor Green

Write-Host ""
Write-Host "2) Agora, no celular, abra o @$($eu.result.username) no Telegram e mande qualquer mensagem (ex.: oi)."
Write-Host "   Esperando sua mensagem..." -ForegroundColor Yellow
$chat = $null
for ($i = 0; $i -lt 60 -and -not $chat; $i++) {
    $up = Invoke-RestMethod "https://api.telegram.org/bot$token/getUpdates"
    $msg = $up.result | Where-Object { $_.message } | Select-Object -Last 1
    if ($msg) { $chat = $msg.message.chat.id } else { Start-Sleep 3 }
}
if (-not $chat) { Write-Host "Não recebi mensagem em 3 minutos. Rode de novo." -ForegroundColor Red; exit 1 }
Write-Host "Chat encontrado!" -ForegroundColor Green

$token | & $gh secret set TELEGRAM_TOKEN --repo $repo
"$chat" | & $gh secret set TELEGRAM_CHAT_ID --repo $repo
Write-Host "Token e chat guardados escondidos no GitHub." -ForegroundColor Green

$texto = "🤖 Robô Caça-Promoção conectado! Vou te avisar aqui quando achar peça boa."
Invoke-RestMethod "https://api.telegram.org/bot$token/sendMessage" -Method Post -ContentType "application/json; charset=utf-8" `
    -Body ([Text.Encoding]::UTF8.GetBytes((@{ chat_id = $chat; text = $texto } | ConvertTo-Json))) | Out-Null
Write-Host ""
Write-Host "PRONTO! Olhe o Telegram: chegou uma mensagem de teste." -ForegroundColor Green
