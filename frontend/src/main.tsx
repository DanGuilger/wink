import "@fontsource-variable/schibsted-grotesk/wght.css";
import "virtual:tokens.css";
import "./styles/base.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Home } from "./home/Home.tsx";

const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root");
createRoot(root).render(
  <StrictMode>
    <Home />
  </StrictMode>,
);
