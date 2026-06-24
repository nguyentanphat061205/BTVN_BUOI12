import tkinter as tk
from tkinter import messagebox
import time

def find_zero(state):
    for i in range(3):
        for j in range(3):
            if state[i][j] == 0:
                return i, j

def state_to_tuple(state):
    return tuple(tuple(row) for row in state)

def get_valid_actions(state):
    x, y = find_zero(state)
    valid_actions = []
    moves_map = {"UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}
    for act, (dx, dy) in moves_map.items():
        if 0 <= x + dx < 3 and 0 <= y + dy < 3:
            valid_actions.append(act)
    return valid_actions

def get_possible_outcomes(state, action):
    x, y = find_zero(state)
    moves_map = {"UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}
    slip_map = {"UP": "LEFT", "DOWN": "RIGHT", "LEFT": "DOWN", "RIGHT": "UP"}
    
    outcomes = []
    dx, dy = moves_map[action]
    nx, ny = x + dx, y + dy
    intended_state = [row[:] for row in state]
    intended_state[x][y], intended_state[nx][ny] = intended_state[nx][ny], intended_state[x][y]
    outcomes.append(intended_state)
    slip_action = slip_map[action]
    sdx, sdy = moves_map[slip_action]
    snx, sny = x + sdx, y + sdy
    if 0 <= snx < 3 and 0 <= sny < 3:
        slip_state = [row[:] for row in state]
        slip_state[x][y], slip_state[snx][sny] = slip_state[snx][sny], slip_state[x][y]
        if slip_state not in outcomes:
            outcomes.append(slip_state)
            
    return outcomes

def and_or_search_generator(initial_state, goal_state, max_depth=5):
    goal_tuple = state_to_tuple(goal_state)
    
    def or_search(state, path, depth):
        state_tup = state_to_tuple(state)
        yield (state, False, None, depth)
        
        if state_tup == goal_tuple:
            return [] 
        if depth >= max_depth:
            return 'FAILURE'
        if state_tup in path:
            return 'FAILURE' 
            
        for action in get_valid_actions(state):
            outcomes = get_possible_outcomes(state, action)
            
            plan_result = {}
            action_failed = False
            for outcome in outcomes:
                sub_plan = yield from or_search(outcome, path + [state_tup], depth + 1)
                if sub_plan == 'FAILURE':
                    action_failed = True
                    break
                plan_result[state_to_tuple(outcome)] = sub_plan
                
            if not action_failed:
                return {action: plan_result} 
                
        return 'FAILURE'
        
    final_plan = yield from or_search(initial_state, [], 0)
    
    if final_plan == 'FAILURE':
        yield (initial_state, True, None, 0)
    else:
        yield (initial_state, True, final_plan, 0) 


def format_conditional_plan(plan, indent=0):
    if not plan: 
        return " " * indent + " ĐẠT ĐÍCH\n"
    
    res = ""
    if isinstance(plan, dict):
        for action, outcomes in plan.items():
            res += " " * indent + f"Thử hành động: [{action}]\n"
            for state_tuple, sub_plan in outcomes.items():
                res += " " * indent + f"  + Nếu bị rơi vào trạng thái:\n"
                res += " " * indent + f"      {state_tuple[0]}\n"
                res += " " * indent + f"      {state_tuple[1]}\n"
                res += " " * indent + f"      {state_tuple[2]}\n"
                res += format_conditional_plan(sub_plan, indent + 6)
    return res

class PuzzleApp:
    def __init__(self, root):
        self.root = root
        self.root.title("8-Puzzle AND-OR Search")
        self.root.geometry("900x650")
        self.root.configure(bg="#f0f2f5")

        self.TILE_SIZE = 80
        self.GAP = 5
        self.tiles = {}
        self.current_display_state = None
        self.is_running = False

        self.search_step_generator = None
        self.nodes_explored = 0
        self.start_time = 0

        self.create_widgets()
        self.set_default_values()

    def create_widgets(self):
        title_lbl = tk.Label(
            self.root,
            text="TÌM KIẾM AND-OR",
            font=("Helvetica", 16, "bold"),
            bg="#f0f2f5",
            fg="#1e293b",
        )
        title_lbl.pack(pady=15)

        input_frame = tk.Frame(self.root, bg="#f0f2f5")
        input_frame.pack(pady=10)

        init_box = tk.LabelFrame(
            input_frame, text=" Trạng thái ban đầu ",
            font=("Arial", 11, "bold"), bg="#f0f2f5", fg="#475569"
        )
        init_box.grid(row=0, column=0, padx=20)
        self.initial_entries = []
        for i in range(3):
            row_entries = []
            for j in range(3):
                e = tk.Entry(init_box, width=3, font=("Arial", 16), justify="center", bd=2)
                e.grid(row=i, column=j, padx=6, pady=6)
                row_entries.append(e)
            self.initial_entries.append(row_entries)

        goal_box = tk.LabelFrame(
            input_frame, text=" Trạng thái đích ",
            font=("Arial", 11, "bold"), bg="#f0f2f5", fg="#475569"
        )
        goal_box.grid(row=0, column=1, padx=20)
        self.goal_entries = []
        for i in range(3):
            row_entries = []
            for j in range(3):
                e = tk.Entry(goal_box, width=3, font=("Arial", 16), justify="center", bd=2)
                e.grid(row=i, column=j, padx=6, pady=6)
                row_entries.append(e)
            self.goal_entries.append(row_entries)

        main_layout = tk.Frame(self.root, bg="#f0f2f5")
        main_layout.pack(pady=15, fill=tk.BOTH, expand=True)

        canvas_container = tk.Frame(main_layout, bg="#cbd5e1", padx=4, pady=4)
        canvas_container.pack(side=tk.LEFT, padx=40)
        canvas_width_height = 3 * self.TILE_SIZE + 4 * self.GAP
        self.canvas = tk.Canvas(
            canvas_container, width=canvas_width_height, height=canvas_width_height,
            bg="#e2e8f0", highlightthickness=0
        )
        self.canvas.pack()

        right_frame = tk.Frame(main_layout, bg="#f0f2f5")
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20)
        self.solve_button = tk.Button(
            right_frame, text=" BẮT ĐẦU TÌM KIẾM ",
            font=("Arial", 12, "bold"), bg="#65a30d", fg="white",
            activebackground="#4d7c0f", activeforeground="white",
            command=self.start_solving, padx=8, pady=8
        )
        self.solve_button.pack(fill=tk.X, pady=5)

        self.status_label = tk.Label(
            right_frame, text="Trạng thái: Sẵn sàng",
            font=("Arial", 11, "italic"), bg="#f0f2f5", fg="#64748b", anchor="w"
        )
        self.status_label.pack(fill=tk.X, pady=5)
        text_frame = tk.Frame(right_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.result_text = tk.Text(
            text_frame, width=40, height=15, font=("Consolas", 10),
            bd=2, relief=tk.SUNKEN, yscrollcommand=scrollbar.set
        )
        self.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.result_text.yview)

    def set_default_values(self):
        start_matrix = [[1, 2, 3], [4, 0, 6], [7, 5, 8]]
        goal_matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 0]]
        for i in range(3):
            for j in range(3):
                self.initial_entries[i][j].insert(0, str(start_matrix[i][j]))
                self.goal_entries[i][j].insert(0, str(goal_matrix[i][j]))
        self.draw_puzzle(start_matrix)

    def read_matrix(self, entries):
        matrix = []
        for i in range(3):
            row = []
            for j in range(3):
                val = entries[i][j].get().strip()
                row.append(int(val) if val else 0)
            matrix.append(row)
        return matrix

    def draw_puzzle(self, state, tile_bg="#ffffff", text_fg="#1e293b"):
        self.canvas.delete("all")
        self.tiles = {}
        self.current_display_state = [row[:] for row in state]
        for i in range(3):
            for j in range(3):
                val = state[i][j]
                if val != 0:
                    x1 = j * self.TILE_SIZE + (j + 1) * self.GAP
                    y1 = i * self.TILE_SIZE + (i + 1) * self.GAP
                    x2 = x1 + self.TILE_SIZE
                    y2 = y1 + self.TILE_SIZE
                    rect_id = self.canvas.create_rectangle(
                        x1, y1, x2, y2, fill=tile_bg, outline="#94a3b8", width=2
                    )
                    text_id = self.canvas.create_text(
                        (x1 + x2) / 2, (y1 + y2) / 2, text=str(val),
                        font=("Arial", 22, "bold"), fill=text_fg
                    )
                    self.tiles[val] = (rect_id, text_id)

    def start_solving(self):
        if self.is_running: return

        try:
            initial = self.read_matrix(self.initial_entries)
            goal = self.read_matrix(self.goal_entries)
            all_nums = sorted([num for row in initial for num in row])
            if all_nums != list(range(9)):
                raise ValueError("Ma trận nhập vào phải chứa đầy đủ các số từ 0 đến 8")

            self.canvas.config(bg="#e2e8f0")
            self.result_text.delete(1.0, tk.END)
            self.solve_button.config(state=tk.DISABLED)
            self.is_running = True
            self.nodes_explored = 0
            self.search_step_generator = and_or_search_generator(initial, goal, max_depth=5)
            self.process_next_search_step()

        except ValueError as ve:
            messagebox.showerror("Lỗi dữ liệu", str(ve))
            self.solve_button.config(state=tk.NORMAL)
            self.is_running = False

    def process_next_search_step(self):
        if not self.is_running: return

        try:
            current_state, is_done, plan, depth = next(self.search_step_generator)
            self.nodes_explored += 1

            if current_state:
                self.draw_puzzle(current_state, tile_bg="#f7fee7", text_fg="#4d7c0f")
                self.status_label.config(
                    text=f"Đang duyệt Node: {self.nodes_explored} | Độ sâu: {depth}"
                )

            if is_done:
                self.status_label.config(text="Đã hoàn tất tìm kiếm")
                
                if plan is None:
                    self.result_text.insert(tk.END, "Thất bại!\n")
                else:
                    self.result_text.insert(tk.END, "TÌM THẤY!\n")
                    self.result_text.insert(tk.END, f"Số lượt duyệt Node: {self.nodes_explored}\n")
                    self.result_text.insert(tk.END, "-"*40 + "\n")
                    formatted_plan = format_conditional_plan(plan)
                    self.result_text.insert(tk.END, formatted_plan)
                    
                    self.canvas.config(bg="#d1fae5")
                    
                self.is_running = False
                self.solve_button.config(state=tk.NORMAL)
                return

            self.root.after(10, self.process_next_search_step)
            
        except StopIteration:
            self.status_label.config(text="Kết thúc.")
            self.is_running = False
            self.solve_button.config(state=tk.NORMAL)


if __name__ == "__main__":
    window = tk.Tk()
    app = PuzzleApp(window)
    window.mainloop()