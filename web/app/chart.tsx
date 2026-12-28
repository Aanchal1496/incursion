'use client'
import {useEffect,useRef} from 'react'
import * as ec from 'echarts/core'
import {BarChart} from 'echarts/charts'
import {GridComponent,TooltipComponent} from 'echarts/components'
import {SVGRenderer} from 'echarts/renderers'
ec.use([BarChart,GridComponent,TooltipComponent,SVGRenderer])
export default function Chart({years}:{years:Record<string,number>}){
 const ref=useRef<HTMLDivElement>(null)
 useEffect(()=>{
 const c=ec.init(ref.current!,undefined,{renderer:'svg'})
 const keys=Object.keys(years).sort()
 c.setOption({grid:{left:42,right:8,top:14,bottom:32},tooltip:{trigger:'axis',renderMode:'richText'},xAxis:{type:'category',data:keys,axisTick:{show:false},axisLine:{show:false},axisLabel:{color:'#56687c',fontSize:11}},yAxis:{type:'value',splitNumber:4,splitLine:{lineStyle:{color:'#e6edf1',type:'dashed'}}},series:[{name:'Tenders',type:'bar',data:keys.map(k=>years[k]),barMaxWidth:38,itemStyle:{color:'#138571',borderRadius:[5,5,0,0]}}]})
 const ob=new ResizeObserver(()=>c.resize()); ob.observe(ref.current!)
 return ()=>{ob.disconnect();c.dispose()}
 },[years])
 return <div className="annualChart" role="img" aria-label={JSON.stringify(years)} ref={ref} style={{height:225}}/>
}
