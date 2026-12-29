import { Slot } from '@radix-ui/react-slot'
import { cva } from 'class-variance-authority'
import { twMerge } from 'tailwind-merge'
const variants = cva('btn', {
  variants: { variant: { default: 'btn-primary', outline: 'btn-outline' } },
  defaultVariants: { variant: 'default' },
})
export function Button({
  asChild,
  variant,
  className,
  ...props
}: React.ComponentProps<'button'> & { asChild?: boolean; variant?: 'outline' | 'default' }) {
  const C = asChild ? Slot : 'button'
  return <C className={twMerge(variants({ variant }), className)} {...props} />
}
