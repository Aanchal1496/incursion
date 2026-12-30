// Selected public line items, transcribed from RS(WTA) high-value orders.
// Keep the published total independent of the rate. This catches inconsistent records.
export const source='https://rb.indianrailways.gov.in/show-directorate/preview/3448'
const steel='Metal & Steel Factory'
const jupiter='Jupiter Tatravagonka Railwheel Factory'
const tz='TZ (Taizhong) Hong Kong International'
const klw='KLW Wheelco'
type Line = [ref:string,date:string,supplier:string,quantity:number,rate:number,total:number]
function group(product:string,basis:'GST extra'|'USD'|'Inclusive',lines:Line[]){
  return lines.map(([ref,date,supplier,quantity,rate,total])=>{
    const expected=Math.round(rate*quantity*(basis==='GST extra'?118:100))/100
    return {ref,date,supplier,quantity,rate,total,product,basis,expected,checked:expected===total}
  })
}

export const orders=[
  ...group('LHB axles · semi-finished','GST extra',[
    ['WT202595100098','2025-10-17',jupiter,9000,106500,1131030000],
    ['WT202595100086','2025-09-11',steel,9000,106500,1131030000],
    ['WT202585100019','2025-02-03',jupiter,3818,106500,479808060],
    ['WT202478100081','2024-10-09',steel,15270,106500,1918980900],
  ]),
  ...group('LHB axles · semi-finished, FIAT bogies','GST extra',[
    ['WT202469100021','2024-02-09',steel,6705,105000,797769000],
    ['WT202364100081','2023-08-30',steel,6077,98735,708014862.10],
  ]),
  ...group('BOXN axle · rough turned','GST extra',[
    ['WT202475100055','2024-07-16',steel,6370,105000,789243000],
  ]),
  ...group('BOXN axle · fully finished','GST extra',[
    ['WT202471100033','2024-04-25',steel,5721,108416,731892564.48],
  ]),
  ...group('BOXN axle · rough turned, 22.9 t','GST extra',[
    ['WT202360100056','2023-07-04',steel,3569,102735,432660233.70],
  ]),
  ...group('LHB wheels · rough turned, FIAT IR bogies','Inclusive',[
    ['WT202610100032','2026-04-01','TES Energy India',21000,70776.28,1486301880],
  ]),
  ...group('BOXN wagon wheels · forged','USD',[
    ['2024/RS(WTA)-552/Wheels/874/2','2025-06-27',klw,20000,846.82,16936400],
    ['2024/RS(WTA)-552/Wheels/874/1','2025-06-05',tz,30000,815,24450000],
    ['2023/RS(WTA)-542/Wheels/874/2','2024-01-08',klw,10000,846.82,8468200],
    ['2023/RS(WTA)-542/Wheels/874/1','2024-01-08',tz,40000,815,32600000],
  ]),
  ...group('LHB wheels · solid forged, FIAT IR bogies','USD',[
    ['WT202598100111','2025-11-14',tz,30000,584.01,17520300],
    ['2024/RS(WTA)-547/Wheels/874/1','2024-07-26',tz,60000,584.01,35040600],
    ['2023/RS(WTA)-543/Wheels/874/1','2023-12-29',tz,60000,584.01,35040600],
    ['2023/RS(WTA)-540/Wheels/874/1','2023-07-12',tz,45000,588.01,26460450],
  ])
]
