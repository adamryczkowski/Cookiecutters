import styled from "@emotion/styled";
import { css, keyframes } from "@emotion/react";
import type { CounterButtonDataShape } from "./types";

const clickAnimation = keyframes`
  0% { transform: scale(1); }
  50% { transform: scale(0.95); }
  100% { transform: scale(1); }
`;

// Scrolling animation for the counter - slides up and fades
const scrollUpAnimation = keyframes`
  0% {
    transform: translateY(100%);
    opacity: 0;
  }
  20% {
    opacity: 1;
  }
  100% {
    transform: translateY(0);
    opacity: 1;
  }
`;

// Scrolling animation for the label - slides from right to left and back (visible marquee)
const scrollLabelAnimation = keyframes`
  0% {
    transform: translateX(0);
  }
  50% {
    transform: translateX(-30%);
  }
  100% {
    transform: translateX(0);
  }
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
    min-width: 160px;
  `,
  medium: css`
    padding: 8px 16px;
    font-size: 14px;
    min-width: 200px;
  `,
  large: css`
    padding: 12px 24px;
    font-size: 16px;
    min-width: 240px;
  `,
};

type StyledButtonProps = Pick<CounterButtonDataShape, "color" | "size">;

export const StyledButton = styled.button<StyledButtonProps>`
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  border: none;
  border-radius: 4px;
  font-family: inherit;
  font-weight: 500;
  cursor: pointer;
  transition: filter 0.2s ease;
  user-select: none;
  overflow: hidden;
  position: relative;
  width: 100%;
  box-sizing: border-box;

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

interface CountBadgeProps {
  isAnimating?: boolean;
}

export const CountBadge = styled.span<CountBadgeProps>`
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
  overflow: hidden;
  position: relative;

  ${({ isAnimating }) =>
    isAnimating &&
    css`
      animation: ${scrollUpAnimation} 0.4s ease-out;
    `}

  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }
`;

// Container for the scrolling number effect
export const CountBadgeContainer = styled.span`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 10px;
  background-color: rgba(255, 255, 255, 0.2);
  overflow: hidden;
  position: relative;
  flex-shrink: 0;
`;

export const CountNumber = styled.span<{ isAnimating?: boolean }>`
  display: inline-block;
  font-size: 12px;
  font-weight: 600;

  ${({ isAnimating }) =>
    isAnimating &&
    css`
      animation: ${scrollUpAnimation} 0.4s ease-out;
    `}

  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }
`;

// Container for the scrolling label effect
export const LabelContainer = styled.span`
  display: inline-block;
  overflow: hidden;
  position: relative;
  flex: 1;
  text-align: left;
`;

// Scrolling label that animates from right to left on click
export const ScrollingLabel = styled.span<{ isAnimating?: boolean }>`
  display: inline-block;
  white-space: nowrap;

  ${({ isAnimating }) =>
    isAnimating &&
    css`
      animation: ${scrollLabelAnimation} 1s ease-in-out;
    `}

  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }
`;
