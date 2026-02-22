/** @type {import('tailwindcss').Config} */
export default {
  // 리액트 파일들을 인식할 수 있도록 content 부분에 파일들을 집어넣음
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}

