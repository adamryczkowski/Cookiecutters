{% raw %}
import { useCallback, useState } from "react";
import type { CounterButtonProps } from "./types";
import { StyledButton, CountBadge } from "./styled-components";

export function CounterButton({
  label,
  count,
  color,
  size,
  disabled,
  setStateValue,
}: CounterButtonProps) {
  const [isFocused, setIsFocused] = useState(false);

  const handleClick = useCallback(() => {
    if (!disabled) {
      setStateValue("num_clicks", count + 1);
    }
  }, [disabled, count, setStateValue]);

  const handleFocus = useCallback(() => setIsFocused(true), []);
  const handleBlur = useCallback(() => setIsFocused(false), []);

  return (
    <StyledButton
      color={color}
      size={size}
      disabled={disabled}
      onClick={handleClick}
      onFocus={handleFocus}
      onBlur={handleBlur}
      aria-label={`${label}, clicked ${count} times`}
      style={{
        outline: isFocused ? "2px solid var(--st-primary-color, #ff4b4b)" : undefined,
        outlineOffset: isFocused ? "2px" : undefined,
      }}
    >
      <span>{label}</span>
      <CountBadge>{count}</CountBadge>
    </StyledButton>
  );
}

export default CounterButton;
{% endraw %}
