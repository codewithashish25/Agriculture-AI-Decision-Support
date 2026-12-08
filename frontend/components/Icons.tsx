/** Small line icons, drawn to match the nav's weight. */
export const Icons = {
  overview: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 10.5 12 4l9 6.5" /><path d="M5 10v9h14v-9" />
    </svg>
  ),
  crop: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 21V9" /><path d="M12 12c0-3 2-5 5-5 0 3-2 5-5 5Z" />
      <path d="M12 16c0-3-2-5-5-5 0 3 2 5 5 5Z" />
    </svg>
  ),
  disease: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 20c0-8 5-14 16-15 1 10-5 16-13 16H4Z" /><path d="M8 18c2-4 5-7 9-9" />
    </svg>
  ),
  yield: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 20h16" /><path d="M7 20v-6" /><path d="M12 20V8" /><path d="M17 20v-9" />
    </svg>
  ),
  price: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M6 5h11" /><path d="M6 9h11" /><path d="M14 5c0 5-3 6-6 6l7 8" />
    </svg>
  ),
  methodology: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 3v6l-5 8a3 3 0 0 0 2.6 4.5h8.8A3 3 0 0 0 19 17l-5-8V3" /><path d="M9 3h6" />
    </svg>
  ),
};

export type IconName = keyof typeof Icons;
