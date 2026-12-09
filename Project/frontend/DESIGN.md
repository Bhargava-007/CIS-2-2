# DESIGN RULES (authoritative; every UI decision must follow these)
Direction: calm, editorial, trustworthy marketplace, like a modern auction house catalogue. Quiet confidence. Content (the item, the price, the time) is the hero.
Color tokens (define once in frontend/src/styles/tokens.css as CSS variables and expose through Tailwind theme; components may only use semantic tokens, never raw hex or default Tailwind palette colors):
  bg #F6F4EF (warm paper) | surface #FBFAF7 | surface-sunken #EFECE4 | border #E2DED3 | border-strong #CFCABB
  fg #1A1C19 (ink) | fg-secondary #5B5F58 | fg-tertiary #6B6F66
  accent #1F5A44 (deep green) | accent-hover #184A38 | accent-subtle #E4EEE8 | on-accent #FFFFFF
  warning #9A5B0B on warning-subtle #F8EBD3 (ending soon only) | danger #A33B2D on danger-subtle #F6E1DD (errors, outbid)
  The accent appears only on primary actions, active/selected state, and the "you are winning" state. Everything else is neutral. Verify all text/background pairs meet WCAG AA with a script and adjust values if any fail.
Typography: display/headings and large prices in Newsreader (serif); UI and body in IBM Plex Sans; self-hosted via @fontsource (no external requests). One type scale, two weights (400 and 500). Sentence case everywhere. Prices and timers use tabular-nums.
Hard bans (treat each as a failing review):
  no gradients of any kind, no glow, no glassmorphism, no neon, no purple/indigo/violet/pink anywhere, no gradient text, no emoji in the UI, no icons inside rounded boxes or circles, no all-caps labels or eyebrow labels above headings, no three-card icon feature grid, no nested cards, no numbered 01/02/03 lists, no hover avatar fans, no green-check-in-circle status marks (use plain text badges), no left color bars on selected rows, no fake testimonials, fake stats, or lorem ipsum, no centered-everything hero, no decorative blobs or illustrations.
Shape and depth: border radius 6px for controls, 8px for panels, nothing larger. Prefer 1px borders over shadows. Shadows only on elements that float (popover, dialog, toast).
Motion: interface transitions 120–200ms, ease-out; exits faster than entries; no bounce, no spring; buttons press to scale(0.98); respect prefers-reduced-motion; nothing animates on page load except skeleton-to-content crossfade. Use motion to confirm a price change (brief 200ms background tint on the price when a new bid arrives), nowhere else.
Layout: generous whitespace, 12-column grid, content max-width 1200px, left-aligned text, strong hierarchy through size and weight rather than color. Real copy written for this product, specific and plain.
Required states for every screen: loading (skeletons shaped like the final content), empty, error with retry, and form validation errors inline.
Accessibility: visible focus rings (2px accent outline, 2px offset), full keyboard navigation, semantic HTML, labels on all inputs, aria-live for bid results and countdown milestones.
Final pass for every UI phase: remove one thing that doesn't earn its place (a subtitle that repeats the heading, an extra badge, an icon beside every label).
