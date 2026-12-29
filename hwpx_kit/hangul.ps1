# 사용자 PC(한컴오피스 2022)에서 실제 한글로 PDF/HWPX 저장. 열려 있는 한글 창과 원본은 건드리지 않음.
# 사용: powershell -ExecutionPolicy Bypass -File hangul.ps1 -Files "C:\...\a.hwpx","C:\...\b.hwp" [-Format PDF|HWPX] [-OutDir C:\...]
param([Parameter(Mandatory=$true)][string]$Files,[ValidateSet('PDF','HWPX')][string]$Format='PDF',[string]$OutDir)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
foreach($f in ($Files -split ';')){
  $in=(Resolve-Path -LiteralPath $f).Path
  $dir= if($OutDir){$OutDir}else{Split-Path $in}
  $out=Join-Path $dir ([IO.Path]::GetFileNameWithoutExtension($in)+'.'+$Format.ToLower())
  if(Test-Path -LiteralPath $out){ "SKIP (이미 있음): $out"; continue }
  $before=@(Get-Process Hwp -ErrorAction SilentlyContinue).Count
  $hwp=New-Object -ComObject HWPFrame.HwpObject
  $null=$hwp.RegisterModule('FilePathCheckDLL','FilePathCheckerModuleExample')
  if($hwp.Path){ "STOP: 이미 문서가 열린 한글에 연결됨 - 아무것도 하지 않음"; break }
  try{
    $type= if($in -like '*.hwp'){'HWP'}else{'HWPX'}
    if(-not $hwp.Open($in,$type,'forceopen:true')){ "OPEN FAILED: $in"; continue }
    if(-not $hwp.SaveAs($out,$Format,'')){ "SAVE FAILED: $out"; continue }
    "OK pages=$($hwp.PageCount) $out"
  } finally {
    $hwp.Clear(1)
    if(@(Get-Process Hwp -ErrorAction SilentlyContinue).Count -gt $before){ $hwp.Quit(); Start-Sleep 3 }
  }
}
