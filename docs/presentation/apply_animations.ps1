# Ajoute des fondus PowerPoint natifs, comme pour HydroWatch.
$ErrorActionPreference = "Stop"
$path = "C:\Users\dell\Desktop\EMSI2026.2027\VI\Projet17_Detection_Comptage\docs\Soutenance_Detection_Comptage.pptx"

$ppt = $null
try { $ppt = [Runtime.InteropServices.Marshal]::GetActiveObject("PowerPoint.Application") } catch {}
if (-not $ppt) {
  $ppt = New-Object -ComObject PowerPoint.Application
  $ppt.Visible = -1
}

for ($i = $ppt.Presentations.Count; $i -ge 1; $i--) {
  $open = $ppt.Presentations.Item($i)
  if ($open.FullName -eq $path) { $open.Close() }
}

$pres = $ppt.Presentations.Open($path, $false, $false, $true)
$fade = 10
$withPrev = 2
$afterPrev = 3

for ($s = 1; $s -le $pres.Slides.Count; $s++) {
  $slide = $pres.Slides.Item($s)
  $seq = $slide.TimeLine.MainSequence
  while ($seq.Count -gt 0) { $seq.Item(1).Delete() }

  $first = $true
  for ($k = 1; $k -le $slide.Shapes.Count; $k++) {
    $sh = $slide.Shapes.Item($k)
    $top = [double]$sh.Top
    $left = [double]$sh.Left
    $text = ""
    if ($sh.HasTextFrame -eq -1 -and $sh.TextFrame.HasText -eq -1) {
      $text = [string]$sh.TextFrame.TextRange.Text
    }
    $chrome = ($top -lt 52) -or ($top -gt 500) -or ($left -lt 8 -and $sh.Width -lt 20)
    if ($text -like "Countline*") { $chrome = $true }
    if ($text -match "^\d{2}\s+/\s+\d{2}$") { $chrome = $true }
    if ($chrome) { continue }

    $trigger = if ($first) { $afterPrev } else { $withPrev }
    $eff = $seq.AddEffect($sh, $fade, 0, $trigger)
    $eff.Timing.Duration = 0.35
    $eff.Timing.TriggerDelayTime = 0
    $first = $false
  }
}

$pres.Save()
Write-Output ("animations ok, slides=" + $pres.Slides.Count)
