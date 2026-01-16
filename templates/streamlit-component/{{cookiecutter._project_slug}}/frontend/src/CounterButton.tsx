{% raw %}
import { useCallback, useState, useEffect, useRef } from "react";
import type { CounterButtonProps } from "./types";
import { StyledButton, CountBadgeContainer, CountNumber } from "./styled-components";

export function CounterButton({
  label,
  count,
  color,
  size,
  disabled,
  setStateValue,
}: CounterButtonProps) {
  const [isFocused, setIsFocused] = useState(false);
  const [isAnimating, setIsAnimating] = useState(false);
  const prevCountRef = useRef(count);

  // Trigger animation when count changes
  useEffect(() => {
    if (prevCountRef.current !== count) {
      setIsAnimating(true);
      prevCountRef.current = count;

      // Reset animation state after animation completes
      const timer = setTimeout(() => {
        setIsAnimating(false);
      }, 400); // Match animation duration

      return () => clearTimeout(timer);
    }
  }, [count]);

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
      <CountBadgeContainer>
        <CountNumber key={count} isAnimating={isAnimating}>
          {count}
        </CountNumber>
      </CountBadgeContainer>
    </StyledButton>
  );
}

export default CounterButton;
{% endraw %}
