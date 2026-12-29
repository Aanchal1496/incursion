'use client'
import { useEffect, useRef } from 'react'
import * as ec from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

ec.use([LineChart, GridComponent, TooltipComponent, SVGRenderer])
type ChartProps = { years: string[]; totals: number[]; flagged: number[] }
export default function Chart({ years, totals, flagged }: ChartProps) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const element = ref.current
    const chart = ec.init(element, undefined, { renderer: 'svg' })
    const ink = '#607088'
    const series = (name: string, data: number[], color: string, fill: string) => ({
      name,
      type: 'line',
      data,
      smooth: 0.32,
      smoothMonotone: 'x',
      symbol: 'circle',
      symbolSize: 7,
      showAllSymbol: true,
      lineStyle: { color, width: 2.7 },
      itemStyle: { borderWidth: 2, color: '#fff', borderColor: color },
      areaStyle: {
        color: new ec.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: fill },
          { offset: 1, color: color + '03' },
        ]),
      },
      emphasis: { scale: 1.4 },
    })
    chart.setOption({
      animation: false,
      textStyle: { fontFamily: 'Inter Variable, Arial, sans-serif' },
      grid: { top: 15, right: 25, bottom: 29, left: 36, outerBoundsMode: 'none' },
      tooltip: {
        trigger: 'axis',
        confine: true,
        renderMode: 'richText',
        backgroundColor: '#11243a',
        borderWidth: 0,
        padding: 12,
        textStyle: { fontSize: 12, color: '#fff' },
        axisPointer: { type: 'line', lineStyle: { color: '#9badbd', type: 'dashed' } },
      },
      xAxis: {
        type: 'category',
        data: years,
        axisLine: { show: false },
        axisTick: { show: false },
        boundaryGap: false,
        axisLabel: { color: ink, fontSize: 11, margin: 13, hideOverlap: true, showMaxLabel: true },
      },
      yAxis: {
        type: 'value',
        splitNumber: 4,
        minInterval: 1,
        axisLabel: {
          color: ink,
          fontSize: 11,
          margin: 12,
          formatter: (v: number) => (v >= 1000 ? v / 1000 + 'k' : v),
        },
        splitLine: { lineStyle: { type: [4, 4], color: '#dfe6ed' } },
      },
      series: [
        series('Total tenders', totals, '#009887', '#00b79557'),
        series('Flagged tenders', flagged, '#6876ea', '#8191ff50'),
      ],
    })
    const ob = new ResizeObserver(() => chart.resize())
    ob.observe(element)
    return () => {
      ob.disconnect()
      chart.dispose()
    }
  }, [years, totals, flagged])
  return (
    <div
      className="annualChart"
      ref={ref}
      role="img"
      aria-label={years
        .map((year, i) => year + ' · ' + totals[i] + ' tenders, ' + flagged[i] + ' flagged')
        .join('. ')}
    />
  )
}
