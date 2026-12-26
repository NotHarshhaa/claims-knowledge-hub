import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";
import { label as wording } from "@/lib/format";

interface Shared {
  name: string;
  label: string;
  help?: React.ReactNode;
  /** Only needed when the page has two fields with the same name. */
  id?: string;
}

export function TextField({
  name,
  label,
  help,
  id = name,
  ...props
}: Shared & React.ComponentProps<"input">) {
  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <Input
        id={id}
        name={name}
        maxLength={255}
        aria-describedby={help ? `${id}-help` : undefined}
        {...props}
      />
      {help && <FieldDescription id={`${id}-help`}>{help}</FieldDescription>}
    </Field>
  );
}

export function TextAreaField({
  name,
  label,
  help,
  id = name,
  ...props
}: Shared & React.ComponentProps<"textarea">) {
  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <Textarea
        id={id}
        name={name}
        maxLength={20000}
        aria-describedby={help ? `${id}-help` : undefined}
        {...props}
      />
      {help && <FieldDescription id={`${id}-help`}>{help}</FieldDescription>}
    </Field>
  );
}

export function SelectField({
  name,
  label,
  help,
  id = name,
  options,
  names = {},
  ...props
}: Shared & {
  options: string[];
  /** Wording for options that need something other than their usual label. */
  names?: Record<string, string>;
} & React.ComponentProps<"select">) {
  const { size: _size, ...rest } = props;
  void _size;
  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <NativeSelect
        id={id}
        name={name}
        className="w-full"
        aria-describedby={help ? `${id}-help` : undefined}
        {...rest}
      >
        {options.map((option) => (
          <NativeSelectOption key={option} value={option}>
            {names[option] ?? wording(option)}
          </NativeSelectOption>
        ))}
      </NativeSelect>
      {help && <FieldDescription id={`${id}-help`}>{help}</FieldDescription>}
    </Field>
  );
}
