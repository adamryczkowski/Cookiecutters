{% raw %}
import { useCallback, useState, useRef } from "react";
import type { CounterButtonProps } from "./types";
import {
  StyledButton,
  CountBadgeContainer,
  CountNumber,
  LabelContainer,
  ScrollingLabel,
} from "./styled-components";

export function CounterButton({
  label,
  count: initialCount,
  color,
  size,
  disabled,
  setStateValue,
}: CounterButtonProps) {
  // Maintain internal count state for immediate UI updates
  // Initialize from the prop, but manage locally for responsiveness
  // We use a ref to track if we've initialized, so we only set from prop once
  const hasInitializedRef = useRef(false);
  const [localCount, setLocalCount] = useState(() => {
    hasInitializedRef.current = true;
    return initialCount;
  });
  const [isFocused, setIsFocused] = useState(false);
  const [isCountAnimating, setIsCountAnimating] = useState(false);
  const [isLabelAnimating, setIsLabelAnimating] = useState(false);
  const labelAnimationTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const countAnimationTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Note: We intentionally don't sync localCount with initialCount on every render
  // because that would reset the count when Streamlit re-renders.
  // The local state is the source of truth for the displayed count.

  const handleClick = useCallback(() => {
    if (!disabled) {
      const newCount = localCount + 1;

      // Update local state immediately for responsive UI
      setLocalCount(newCount);

      // Trigger animations immediately on click
      setIsCountAnimating(true);
      setIsLabelAnimating(true);

      // Clear any existing timers
      if (countAnimationTimerRef.current) {
        clearTimeout(countAnimationTimerRef.current);
      }
      if (labelAnimationTimerRef.current) {
        clearTimeout(labelAnimationTimerRef.current);
      }

      // Reset count animation state after animation completes (400ms)
      countAnimationTimerRef.current = setTimeout(() => {
        setIsCountAnimating(false);
      }, 400);

      // Reset label animation state after animation completes (1000ms)
      labelAnimationTimerRef.current = setTimeout(() => {
        setIsLabelAnimating(false);
      }, 1000);

      // Update the state value to sync with Python
      setStateValue("num_clicks", newCount);
    }
  }, [disabled, localCount, setStateValue]);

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
      aria-label={`${label}, clicked ${localCount} times`}
      style={{
        outline: isFocused ? "2px solid var(--st-primary-color, #ff4b4b)" : undefined,
        outlineOffset: isFocused ? "2px" : undefined,
      }}
    >
      <LabelContainer>
        <ScrollingLabel key={`label-${localCount}`} isAnimating={isLabelAnimating}>
          {label}
        </ScrollingLabel>
      </LabelContainer>
      <CountBadgeContainer>
        <CountNumber key={localCount} isAnimating={isCountAnimating}>
          {localCount}
        </CountNumber>
      </CountBadgeContainer>
    </StyledButton>
  );
}

export default CounterButton;
{% endraw %}
