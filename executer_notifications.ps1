
$Projet = "C:\Users\pc\Bibliotheque_Numerique\backend"

Set-Location $Projet

$Python = Join-Path $Projet "venv\Scripts\python.exe"

$Journal = Join-Path $Projet "logs_notifications.txt"

try {
    $DateExecution = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

    "========== $DateExecution ==========" |
        Out-File -FilePath $Journal -Append -Encoding utf8

    & $Python -X utf8 manage.py envoyer_notifications 2>&1 |
        Out-File -FilePath $Journal -Append -Encoding utf8

    if ($LASTEXITCODE -ne 0) {
        "ERREUR : la commande Django a échoué." |
            Out-File -FilePath $Journal -Append -Encoding utf8
    }
    else {
        "Execution terminee avec succes." |
            Out-File -FilePath $Journal -Append -Encoding utf8
    }
}
catch {
    $_ | Out-File -FilePath $Journal -Append -Encoding utf8
}