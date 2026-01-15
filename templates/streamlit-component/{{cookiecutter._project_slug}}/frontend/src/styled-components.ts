import styled from "@emotion/styled";
import { css, keyframes } from "@emotion/react";
import type { CounterButtonDataShape } from "./types";

const clickAnimation = keyframes`
  0% { transform: scale(1); }
  50% { transform: scale(0.95); }
  100% { transform: scale(1); }
`;

const colorVariants = {
  primary: css`
    background-color: var(--st-primary-color, #ff4b4b);
    color: white;
  `,
  secondary: css`
    background-color: var(--st-secondary-background-color, #f0f2f6);
    color: var(--st-text-color, #262730);
  `,
  success: css`
    background-color: #28a745;
    color: white;
  `,
  danger: css`
    background-color: #dc3545;
    color: white;
  `,
};

const sizeVariants = {
  small: css`
    padding: 4px 8px;
    font-size: 12px;
  `,
  medium: css`
    padding: 8px 16px;
    font-size: 14px;
  `,
  large: css`
    padding: 12px 24px;
    font-size: 16px;
  `,
};

type StyledButtonProps = Pick<CounterButtonDataShape, "color" | "size">;

export const StyledButton = styled.button<StyledButtonProps>`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: none;
  border-radius: 4px;
  font-family: inherit;
  font-weight: 500;
  cursor: pointer;
  transition: filter 0.2s ease;
  user-select: none;

  ${({ color }) => colorVariants[color]}
  ${({ size }) => sizeVariants[size]}

  &:hover:not(:disabled) {
    filter: brightness(1.1);
  }

  &:active:not(:disabled) {
    animation: ${clickAnimation} 0.1s ease;
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  @media (prefers-reduced-motion: reduce) {
    transition: none;
    &:active:not(:disabled) {
      animation: none;
    }
  }
`;

export const CountBadge = styled.span`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 10px;
  background-color: rgba(255, 255, 255, 0.2);
  font-size: 12px;
  font-weight: 600;
`;
