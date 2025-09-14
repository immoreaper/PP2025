import tkinter as tk
from tkinter import ttk, messagebox
import requests
import sys
import os

BASE_URL = "http://127.0.0.1:5000"


class HistoryWindow:
    def __init__(self, parent, request_id, cabinet_number):
        self.window = tk.Toplevel(parent)
        self.window.title(f"История заявки #{request_id} (Кабинет: {cabinet_number})")
        self.window.geometry("800x400")
        self.request_id = request_id

        columns = ("timestamp", "changed_by", "old_status", "new_status")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=15)

        self.tree.heading("timestamp", text="Время изменения")
        self.tree.heading("changed_by", text="Кем изменено")
        self.tree.heading("old_status", text="Предыдущий статус")
        self.tree.heading("new_status", text="Новый статус")

        self.tree.column("timestamp", width=150)
        self.tree.column("changed_by", width=100)
        self.tree.column("old_status", width=120)
        self.tree.column("new_status", width=120)

        self.tree.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)

        tk.Button(self.window, text="Закрыть", command=self.window.destroy).pack(pady=10)

        self.load_history()

    def load_history(self):
        try:
            response = requests.get(f"{BASE_URL}/get_history/{self.request_id}")
            history = response.json()

            for record in history:
                old_status = record['old_status'] or "—"
                self.tree.insert("", "end", values=(
                    record['changed_at'],
                    record['changed_by'],
                    old_status,
                    record['new_status']
                ))

        except:
            messagebox.showerror("Ошибка", "Не удалось загрузить историю")


class ServerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Панель управления заявками - Сервер")
        self.root.geometry("1200x700")

        # Установка иконки
        self.set_icon()

        self.last_update_time = None
        self.current_filter = "ВСЕ"
        self.last_request_count = 0

        control_frame = tk.Frame(root)
        control_frame.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(control_frame, text="Фильтр по статусу:").pack(side=tk.LEFT, padx=5)
        self.filter_var = tk.StringVar(value="ВСЕ")
        filter_combo = ttk.Combobox(control_frame, textvariable=self.filter_var,
                                    values=["ВСЕ", "НОВАЯ", "В ПРОЦЕССЕ", "ОТЛОЖЕНО", "ОТМЕНЕНА", "ВЫПОЛНЕНО"],
                                    state="readonly", width=15)
        filter_combo.pack(side=tk.LEFT, padx=5)
        filter_combo.bind("<<ComboboxSelected>>", self.apply_filter)

        tk.Button(control_frame, text="Обновить список", command=self.load_requests,
                  bg="lightblue").pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="ОБНУЛИТЬ ID", command=self.reset_ids,
                  bg="red", fg="white", font=("Arial", 10, "bold")).pack(side=tk.RIGHT, padx=5)

        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = tk.Label(root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        action_frame = tk.Frame(root)
        action_frame.pack(pady=5, padx=20, fill=tk.X)

        tk.Label(action_frame, text="Изменить статус:").pack(side=tk.LEFT)
        self.status_combo_var = tk.StringVar(value="НОВАЯ")
        status_combo = ttk.Combobox(action_frame, textvariable=self.status_combo_var,
                                    values=["НОВАЯ", "В ПРОЦЕССЕ", "ОТЛОЖЕНО", "ОТМЕНЕНА", "ВЫПОЛНЕНО"],
                                    state="readonly", width=15)
        status_combo.pack(side=tk.LEFT, padx=5)

        tk.Button(action_frame, text="Обновить статус", command=self.update_selected_status,
                  bg="lightgreen").pack(side=tk.LEFT, padx=5)
        tk.Button(action_frame, text="История изменений", command=self.show_history,
                  bg="lightyellow").pack(side=tk.LEFT, padx=5)
        tk.Button(action_frame, text="Удалить заявку", command=self.delete_selected_request,
                  bg="lightcoral").pack(side=tk.LEFT, padx=5)

        columns = ("id", "cabinet", "type", "description", "status")
        self.tree = ttk.Treeview(root, columns=columns, show="headings", height=25)

        self.tree.heading("id", text="ID")
        self.tree.heading("cabinet", text="Кабинет")
        self.tree.heading("type", text="Тип проблемы")
        self.tree.heading("description", text="Описание")
        self.tree.heading("status", text="Статус")

        self.tree.column("id", width=40)
        self.tree.column("cabinet", width=70)
        self.tree.column("type", width=120)
        self.tree.column("description", width=400)
        self.tree.column("status", width=100)

        self.tree.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

        self.tree.bind("<Double-1>", self.on_double_click)

        self.setup_treeview_colors()
        self.load_requests()
        self.auto_update()

    def set_icon(self):
        """Устанавливает иконку приложения"""
        try:
            if getattr(sys, 'frozen', False):
                base_path = sys._MEIPASS
            else:
                base_path = os.path.dirname(os.path.abspath(__file__))

            icon_path = os.path.join(base_path, 'server_icon.ico')
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except:
            pass

    def setup_treeview_colors(self):
        self.tree.tag_configure('NEW', background='lightyellow')
        self.tree.tag_configure('IN_PROGRESS', background='lightblue')
        self.tree.tag_configure('POSTPONED', background='lightgray')
        self.tree.tag_configure('CANCELLED', background='lightcoral')
        self.tree.tag_configure('COMPLETED', background='lightgreen')

    def get_tag_for_status(self, status):
        status_map = {
            "НОВАЯ": "NEW",
            "В ПРОЦЕССЕ": "IN_PROGRESS",
            "ОТЛОЖЕНО": "POSTPONED",
            "ОТМЕНЕНА": "CANCELLED",
            "ВЫПОЛНЕНО": "COMPLETED"
        }
        return status_map.get(status, "")

    def on_double_click(self, event):
        self.show_history()

    def show_history(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Предупреждение", "Выберите заявку для просмотра истории!")
            return

        request_id = self.tree.item(selected_item[0])['values'][0]
        cabinet_number = self.tree.item(selected_item[0])['values'][1]

        HistoryWindow(self.root, request_id, cabinet_number)

    def apply_filter(self, event=None):
        self.current_filter = self.filter_var.get()
        self.load_requests()

    def load_requests(self):
        try:
            response = requests.get(f"{BASE_URL}/get_requests")
            requests_list = response.json()

            current_count = len(requests_list)
            if self.last_request_count > 0 and current_count > self.last_request_count:
                self.show_new_request_notification(current_count - self.last_request_count)
            self.last_request_count = current_count

            for item in self.tree.get_children():
                self.tree.delete(item)

            for req in requests_list:
                if self.current_filter == "ВСЕ" or req['status'] == self.current_filter:
                    tag = self.get_tag_for_status(req['status'])
                    self.tree.insert("", "end", values=(
                        req['id'],
                        req['cabinet_number'],
                        req['problem_type'],
                        req['description'],
                        req['status']
                    ), tags=(tag,))

            self.status_var.set(f"Загружено {len(requests_list)} заявок")

        except:
            self.status_var.set("Ошибка загрузки заявок")

    def show_new_request_notification(self, new_count):
        self.root.bell()
        self.status_var.set(f"⚠️ Поступило {new_count} новых заявок!")

    def auto_update(self):
        self.load_requests()
        self.root.after(30000, self.auto_update)

    def reset_ids(self):
        if not messagebox.askyesno(
                "ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ",
                "ВНИМАНИЕ! Это действие:\n\n"
                "• УДАЛИТ ВСЕ ЗАЯВКИ\n"
                "• СБРОСИТ СЧЕТЧИК ID\n"
                "• ДАННЫЕ НЕЛЬЗЯ БУДЕТ ВОССТАНОВИТЬ\n\n"
                "Вы уверены, что хотите продолжить?",
                icon='warning'
        ):
            return

        try:
            response = requests.post(f"{BASE_URL}/reset_ids")
            if response.status_code == 200:
                messagebox.showinfo("Успех", response.json()["message"])
                self.load_requests()
                self.status_var.set("Все заявки удалены. ID обнулены.")
            else:
                messagebox.showerror("Ошибка", "Не удалось обнулить ID")
        except:
            messagebox.showerror("Ошибка", "Ошибка соединения")

    def update_selected_status(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Предупреждение", "Выберите заявку для обновления статуса!")
            return

        new_status = self.status_combo_var.get()
        request_id = self.tree.item(selected_item[0])['values'][0]

        try:
            response = requests.post(f"{BASE_URL}/update_status/{request_id}",
                                     json={"status": new_status, "changed_by": "admin"})
            if response.status_code == 200:
                messagebox.showinfo("Успех", "Статус заявки обновлен!")
                self.load_requests()
            else:
                messagebox.showerror("Ошибка", "Не удалось обновить статус")
        except:
            messagebox.showerror("Ошибка", "Ошибка соединения")

    def delete_selected_request(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Предупреждение", "Выберите заявку для удаления!")
            return

        request_id = self.tree.item(selected_item[0])['values'][0]

        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите удалить эту заявку?"):
            try:
                response = requests.delete(f"{BASE_URL}/delete_request/{request_id}")
                if response.status_code == 200:
                    messagebox.showinfo("Успех", "Заявка удалена!")
                    self.load_requests()
                else:
                    messagebox.showerror("Ошибка", "Не удалось удалить заявку")
            except:
                messagebox.showerror("Ошибка", "Ошибка соединения")


if __name__ == "__main__":
    root = tk.Tk()
    app = ServerApp(root)
    root.mainloop()