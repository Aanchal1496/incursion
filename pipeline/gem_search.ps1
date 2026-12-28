param([string]$Term="Plain Copier Paper", [int]$Page=1, [string]$Mode="fullText")
$ErrorActionPreference="Stop"
$url='https://bidplus.gem.gov.in/all-bids'
$form=Invoke-WebRequest $url -SessionVariable searchSession -TimeoutSec 20
if ($Mode -eq 'help') {
    ($form.Content -split "`n") | Select-String 'searchType|postdata\.|postdata =|postdata\[' | ForEach-Object {$_.Line.Trim()}
    return
}
$formKey=[regex]::Match($form.Content,"'csrf_bd_gem_nk': '([a-zA-Z0-9]+)'").Groups[1].Value
if(!$formKey){throw "Search form unavailable"}
$query=@{param=@{searchBid=$Term;searchType=$Mode};filter=@{bidStatusType='bidrastatus';byStatus='bid_awarded';byType='all';highBidValue='';byEndDate=@{from='';to=''};sort='Bid-End-Date-Latest'};page=$Page} | ConvertTo-Json -Depth 6 -Compress
$results=Invoke-RestMethod "$url-data" -Method Post -WebSession $searchSession -Body @{payload=$query;csrf_bd_gem_nk=$formKey} -TimeoutSec 20
if(!$results.response.response){throw "No public results"}
foreach($doc in $results.response.response.docs){
    [PSCustomObject]@{id=$doc.b_id[0];reference=$doc.b_bid_number[0];category=$doc.b_category_name[0];quantity=$doc.b_total_quantity[0]}
}
