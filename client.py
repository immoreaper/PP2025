import tkinter as tk
from tkinter import messagebox
import requests


class ClientApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Клиент техподдержки")
        self.root.geometry("500x450")

        self.SERVER_URL = "http://127.0.0.1:5000"
        self.create_widgets()
        self.check_connection()

    def create_widgets(self):
        # Заголовок
        title_label = tk.Label(self.root, text="Форма подачи заявки", font=("Arial", 14, "bold"))
        title_label.pack(pady=10)

        # Поле для номера кабинета
        tk.Label(self.root, text="Номер кабинета:", font=("Arial", 12)).pack(pady=5)
        self.cabinet_entry = tk.Entry(self.root, font=("Arial", 12), width=30)
        self.cabinet_entry.pack(pady=5)

        # Выбор типа поломки
        tk.Label(self.root, text="Тип поломки:", font=("Arial", 12)).pack(pady=5)
        self.problem_var = tk.StringVar(value="программный сбой")

        problem_frame = tk.Frame(self.root)
        problem_frame.pack(pady=5)

        problems = [
            ("программный сбой", "программный сбой"),
            ("аппаратная неисправность", "аппаратная неисправность"),
            ("другое", "другое")
        ]

        for text, value in problems:
            tk.Radiobutton(problem_frame, text=text, variable=self.problem_var,
                           value=value, font=("Arial", 11)).pack(side=tk.LEFT, padx=10)

        # Поле для описания проблемы
        tk.Label(self.root, text="Подробное описание:", font=("Arial", 12)).pack(pady=5)
        self.description_entry = tk.Text(self.root, height=8, width=50, font=("Arial", 11))
        self.description_entry.pack(pady=5, padx=20)

        # Кнопка отправки
        send_btn = tk.Button(self.root, text="Отправить заявку", command=self.send_request,
                             bg="#4CAF50", fg="white", font=("Arial", 12, "bold"), height=2, width=20)
        send_btn.pack(pady=20)

        # Статус бар
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = tk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN,
                              anchor=tk.W, font=("Arial", 10))
        status_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)

    def check_connection(self):
        """Проверяет подключение к серверу при запуске"""
        try:
            response = requests.get(f"{self.SERVER_URL}/", timeout=3)
            if response.status_code == 200:
                self.status_var.set("✓ Сервер доступен")
            else:
                self.status_var.set("✗ Сервер недоступен")
        except:
            self.status_var.set("✗ Сервер недоступен")

    def send_request(self):
        """Отправляет заявку на сервер"""
        cabinet = self.cabinet_entry.get().strip()
        problem_type = self.problem_var.get()
        description = self.description_entry.get("1.0", tk.END).strip()

        # Проверяем заполненность полей
        if not cabinet:
            messagebox.showwarning("Ошибка", "Введите номер кабинета!")
            return

        if not description:
            messagebox.showwarning("Ошибка", "Введите описание проблемы!")
            return

        # Подготавливаем данные для отправки
        data = {
            "cabinet": cabinet,
            "problem_type": problem_type,
            "description": description
        }

        self.status_var.set("Отправка заявки...")
        self.root.update()

        try:
            response = requests.post(
                f"{self.SERVER_URL}/add_request",
                json=data,
                timeout=10,
                headers={'Content-Type': 'application/json'}
            )

            if response.status_code == 200:
                result = response.json()
                messagebox.showinfo("Успех", result.get("message", "Заявка успешно отправлена!"))
                self.clear_form()
                self.status_var.set("✓ Заявка отправлена")
            else:
                error_msg = f"Ошибка сервера: {response.status_code}"
                try:
                    error_data = response.json()
                    if 'error' in error_data:
                        error_msg += f"\n{error_data['error']}"
                except:
                    pass
                messagebox.showerror("Ошибка", error_msg)
                self.status_var.set(f"✗ Ошибка: {response.status_code}")

        except requests.exceptions.ConnectionError:
            messagebox.showerror("Ошибка подключения",
                                 "Не удалось подключиться к серверу.\n"
                                 "Проверьте:\n"
                                 "• Запущен ли сервер\n"
                                 "• Адрес: http://127.0.0.1:5000\n"
                                 "• Брандмауэр")
            self.status_var.set("✗ Ошибка подключения")

        except requests.exceptions.Timeout:
            messagebox.showerror("Таймаут", "Сервер не отвечает. Попробуйте позже.")
            self.status_var.set("✗ Таймаут соединения")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка: {str(e)}")
            self.status_var.set("✗ Неизвестная ошибка")

    def clear_form(self):
        """Очищает форму после успешной отправки"""
        self.cabinet_entry.delete(0, tk.END)
        self.problem_var.set("программный сбой")
        self.description_entry.delete("1.0", tk.END)


def main():
    root = tk.Tk()
    app = ClientApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()