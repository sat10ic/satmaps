import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@/components/arc/foundation.css";
import "@/skin.css";
import "@/app.css";
import "@/theme/tokens.css";
import "@/theme/init";
import App from "./App";
import "@/theme/skin.css";
import "@/theme/ux2.css";
import "@/theme/chrome.css";
import "@/theme/act.css";
import "@/theme/clean-skin.css";
import { installPanelScroll } from "@/lib/panelScroll";
installPanelScroll();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
