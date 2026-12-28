import {Slot} from '@radix-ui/react-slot'
import {cva} from 'class-variance-authority'
import {twMerge} from 'tailwind-merge'
const variants=cva("inline-flex items-center justify-center gap-2 rounded-lg font-semibold disabled:opacity-40",{variants:{variant:{default:"bg-emerald-700 text-white hover:bg-emerald-800",outline:"border bg-white hover:bg-slate-50"}},defaultVariants:{variant:"default"}})
export function Button({asChild,variant,className,...props}:React.ComponentProps<'button'>&{asChild?:boolean,variant?:'outline'|'default'}){
 const C=asChild?Slot:'button'
 return <C className={twMerge(variants({variant}),className)} {...props}/>
}
