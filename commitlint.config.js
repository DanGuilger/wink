export default {
  extends: ["@commitlint/config-conventional"],
  rules: {
    // Links in the body can be longer than any limit.
    "body-max-line-length": [0],
    "footer-max-line-length": [0],
  },
};
