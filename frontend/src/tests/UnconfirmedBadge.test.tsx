import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom/vitest';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';

describe('UnconfirmedBadge Component', () => {
  it('renders unconfirmed text and default tooltip title', () => {
    render(<UnconfirmedBadge />);
    const badge = screen.getByText('Unconfirmed');
    expect(badge).toBeInTheDocument();
    expect(badge.parentElement).toHaveAttribute(
      'title',
      'Inferred default from legacy sheet. Awaiting official school sign-off.'
    );
  });

  it('renders custom tooltip title when provided', () => {
    render(<UnconfirmedBadge title="Custom policy notice" />);
    const badge = screen.getByText('Unconfirmed');
    expect(badge.parentElement).toHaveAttribute('title', 'Custom policy notice');
  });
});
