// Shared theme: M3 (citizen) should copy this file as-is so both apps match.
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#0F2447', navy: '#17376B', sky: '#DCE6F5',
        orange: { DEFAULT: '#E9732B', deep: '#B93815', soft: '#FBE3D2' },
        cream: { DEFAULT: '#FBF5E8', 2: '#F3EAD6' },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'sans-serif'],
        sans: ['"DM Sans"', 'sans-serif'],
      },
    },
  },
};
