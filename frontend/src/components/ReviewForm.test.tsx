// @vitest-environment jsdom
import {
  render,
  screen,
  fireEvent,
  waitFor,
  cleanup,
} from "@testing-library/react";
import { afterEach, describe, it, expect, vi } from "vitest";
import ReviewForm from "./ReviewForm";
afterEach(cleanup);
describe("ReviewForm", () => {
  it("blocks short text and submits rating and normalized tags", async () => {
    const save = vi.fn().mockResolvedValue(undefined);
    render(<ReviewForm onSave={save} />);
    const button = screen.getByRole("button", {
      name: "Отправить на модерацию",
    }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText("Текст отзыва"), {
      target: { value: "Это полезный результат исследования" },
    });
    fireEvent.change(screen.getByLabelText("Теги через запятую"), {
      target: { value: "метод, данные, метод" },
    });
    expect(button.disabled).toBe(false);
    fireEvent.click(button);
    await waitFor(() =>
      expect(save).toHaveBeenCalledWith({
        rating: 5,
        text: "Это полезный результат исследования",
        tags: ["метод", "данные"],
      }),
    );
  });
});
