$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$report = @{ matched=0; no_pdf=0; rejected=0; warnings=@(); files=@() }
$cutoff = (Get-Date).AddDays(-180)
$folderCount = 0
$fileCount = 0
$wanted = $env:FINANS_OUTLOOK_ACCOUNT
$base = $env:FINANS_OUTLOOK_TEMP
function Visit-Folder($folder, $dateField) {
    $script:folderCount++
    if ($script:folderCount -gt 100) { throw 'FOLDER_LIMIT' }
    $items = $folder.Items
    $items.Sort("[$dateField]", $true)
    $inspected = 0
    foreach ($item in $items) {
        $inspected++
        if ($inspected -gt 10000) { $script:report.warnings += 'FOLDER_ITEM_LIMIT'; break }
        if ($item.Class -ne 43) { continue }
        if ($item.$dateField -lt $cutoff) { break }
        $subjectMatch = [string]$item.Subject -match 'wings'
        $pdfs = @()
        foreach ($att in $item.Attachments) {
            $name = [string]$att.FileName
            if ($name -notmatch '\.pdf$') { continue }
            if ($subjectMatch -or $name -match 'wings') { $pdfs += $att }
        }
        if (-not $subjectMatch -and $pdfs.Count -eq 0) { continue }
        $script:report.matched++
        if ($pdfs.Count -eq 0) { $script:report.no_pdf++; continue }
        foreach ($att in $pdfs) {
            if ($att.Size -gt 15728640 -or $fileCount -ge 100) { $script:report.rejected++; continue }
            $script:fileCount++
            $name = 'statement_' + $script:fileCount + '.pdf'
            try {
                $att.SaveAsFile((Join-Path $base $name))
                $script:report.files += $name
            } catch { $script:report.rejected++ }
        }
    }
    foreach ($sub in $folder.Folders) { Visit-Folder $sub $dateField }
}
try {
    $app = New-Object -ComObject Outlook.Application
    $session = $app.Session
    $account = $null
    foreach ($a in $session.Accounts) {
        if ([string]$a.SmtpAddress -eq $wanted) { $account=$a; break }
    }
    if ($null -eq $account) { throw 'ACCOUNT_NOT_FOUND' }
    $store = $account.DeliveryStore
    if ($null -eq $store) { throw 'STORE_NOT_FOUND' }
    Visit-Folder ($store.GetDefaultFolder(6)) 'ReceivedTime'
    Visit-Folder ($store.GetDefaultFolder(5)) 'SentOn'
    $report | ConvertTo-Json -Compress -Depth 4
} catch {
    $code = $_.Exception.Message
    if ($code -notin @('ACCOUNT_NOT_FOUND','STORE_NOT_FOUND','FOLDER_LIMIT')) { $code = 'OUTLOOK_COM_ERROR' }
    @{error=$code} | ConvertTo-Json -Compress
    exit 1
}
