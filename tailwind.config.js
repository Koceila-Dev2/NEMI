/**
 * Tailwind CSS 3.4, built with the standalone CLI (no Node project). See docs/frontend.md.
 *
 * Colors follow the "Foundations" page of the Figma file: each one has a fixed meaning.
 */
module.exports = {
  content: [
    "./app/templates/**/*.html",
    "./app/*/templates/**/*.html",
    "./app/*/templatetags/*.py",
    "./app/dashboard/display.py",
    "./app/static/js/nemi.js",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#0A0A25", // Night ink: headings, text, sidebar
        brand: { DEFAULT: "#573EEC", soft: "#EEEBFD" }, // NEMI indigo: logo, accents
        action: { DEFAULT: "#2B2BA8", hover: "#22228A", soft: "#E9E9F8" }, // buttons, links
        success: { DEFAULT: "#0F766E", soft: "#E3F2F0" }, // Compliant teal: deleted, connected
        warning: { DEFAULT: "#C2410C", soft: "#FCEDE5" }, // Deadline orange: deadline, info
        danger: { DEFAULT: "#BE123C", soft: "#FCE8EC" }, // Deletion raspberry: irreversible
        muted: "#5B6474", // Slate: secondary text
        line: { DEFAULT: "#E1E6F0", soft: "#F1F3F8" }, // Mist: borders, dividers
        canvas: "#EEF3FD", // Sky: page background
      },
      fontFamily: {
        sans: [
          '"Inter var"',
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
      },
      fontSize: {
        h1: ["2rem", { lineHeight: "2.5rem", fontWeight: "800", letterSpacing: "-0.02em" }],
        h2: ["1.5rem", { lineHeight: "2rem", fontWeight: "800", letterSpacing: "-0.015em" }],
        h3: ["1.25rem", { lineHeight: "1.75rem", fontWeight: "700" }],
        label: ["0.75rem", { lineHeight: "1rem", fontWeight: "500", letterSpacing: "0.04em" }],
      },
      boxShadow: {
        card: "0 1px 2px rgb(10 10 37 / 0.04), 0 1px 3px rgb(10 10 37 / 0.03)",
        lift: "0 8px 24px -12px rgb(10 10 37 / 0.18)",
      },
      transitionTimingFunction: {
        smooth: "cubic-bezier(0.2, 0.8, 0.2, 1)",
      },
    },
  },
  plugins: [],
};
