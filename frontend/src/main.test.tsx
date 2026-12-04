import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { App } from "./App";

describe("welcome page", () => {
  it("shows the Vietnamese introduction and simulation disclaimer", () => {
    const markup = renderToStaticMarkup(<App />);

    expect(markup).toContain("Fin Quest");
    expect(markup).toContain("Đây là công cụ mô phỏng, không phải lời khuyên tài chính.");
  });
});
