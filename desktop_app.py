from __future__ import annotations

import os
import queue
import random
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app.database import delete_run, get_export_path, get_run, initialize_database, list_runs, save_run
from app.models import CoverageMode, SolveRequest, SolverProfile
from app.solver import compare_profiles, solve_request


class DesktopApp:
    TRANSLATIONS = {
        "en": {
            "window_title": "Optimal Samples Selection System",
            "header_title": "An Optimal Samples Selection System",
            "language": "Language",
            "parameters": "Parameters",
            "current_result": "Current Result",
            "saved_runs": "Saved Runs",
            "groups": "Groups",
            "profile_comparison": "Profile Comparison",
            "summary_tab": "Summary",
            "groups_tab": "Groups",
            "compare_tab": "Comparison",
            "numbers_label": "Selected numbers",
            "coverage_mode": "Coverage mode",
            "solver_profile": "Solver profile",
            "full_candidates": "Full candidate search",
            "quota": "Quota",
            "random_button": "Randomly Select n Numbers",
            "solve_button": "Solve and Save",
            "compare_button": "Compare Profiles",
            "view_button": "View",
            "open_export_button": "Open Export Folder",
            "delete_button": "Delete",
            "native_ready": "Native desktop mode is ready.",
            "random_done": "Random numbers generated in the native desktop application.",
            "solve_done": "Solved and saved in the native desktop application.",
            "compare_done": "Compared FAST, BALANCED, and STRONG in the native desktop application.",
            "loaded_done": "Loaded a saved run in the native desktop application.",
            "deleted_done": "Deleted the selected run.",
            "no_groups": "No groups returned.",
            "no_compare": "No comparison result.",
            "no_saved_groups": "No saved groups.",
            "export_missing": "Export file not found.",
            "yes": "Yes",
            "no": "No",
            "run": "Run",
            "saved_run": "Saved Run",
            "profile": "Profile",
            "result_groups": "Result groups",
            "strategy": "Strategy",
            "lower_bound": "Lower bound estimate",
            "runtime": "Runtime",
            "coverage_verified": "Coverage verified",
            "pruned_groups": "Groups removed by pruning",
            "repair_improvements": "Repair improvements",
            "restarts_used": "Restarts used",
            "candidate_groups": "Candidate groups considered",
            "coverage_targets": "Coverage targets",
            "sampled_candidates": "Sampled candidates",
            "exact_eligible": "Exact search eligible",
            "exact_attempted": "Exact search attempted",
            "exact_succeeded": "Exact search succeeded",
            "exact_note": "Exact search note",
            "export_file": "Export DB file",
            "storage_name": "Storage name",
            "created_at": "Created at",
            "parameters_line": "Parameters",
            "mode": "Mode",
            "numbers": "Numbers",
            "export_folder_line": "Export folder",
            "compare_rank_line": "{index}. {profile}",
            "compare_result_line": "Result groups: {count}",
            "compare_runtime_line": "Runtime: {runtime} ms",
            "compare_strategy_line": "Strategy: {strategy}",
            "compare_candidate_line": "Candidates: {count}",
            "compare_lower_line": "Lower bound: {value}",
            "compare_sampled_line": "Sampled candidates: {value}",
            "compare_exact_line": "Exact succeeded: {value}",
            "input_error": "Input Error",
            "solve_error": "Solve Error",
            "compare_error": "Compare Error",
            "missing_run": "Missing Run",
            "missing_run_detail": "The selected run could not be found.",
            "missing_run_delete": "The selected run could not be deleted.",
            "export_missing_title": "Export Missing",
            "export_missing_detail": "No export file was found for this run.",
            "delete_title": "Delete Run",
            "delete_confirm": "Delete the selected run and its export file?",
            "n_le_m": "n must be less than or equal to m",
        },
        "zh": {
            "window_title": "最优样本选择系统",
            "header_title": "最优样本选择系统",
            "language": "语言",
            "parameters": "参数设置",
            "current_result": "当前结果",
            "saved_runs": "已保存记录",
            "groups": "分组结果",
            "profile_comparison": "算法档位对比",
            "summary_tab": "结果摘要",
            "groups_tab": "分组详情",
            "compare_tab": "对比结果",
            "numbers_label": "已选数字",
            "coverage_mode": "覆盖模式",
            "solver_profile": "求解档位",
            "full_candidates": "全量候选",
            "quota": "配额",
            "random_button": "随机选择 n 个数字",
            "solve_button": "求解并保存",
            "compare_button": "比较不同档位",
            "view_button": "查看",
            "open_export_button": "打开导出目录",
            "delete_button": "删除",
            "native_ready": "原生桌面模式已就绪。",
            "random_done": "已在原生桌面应用中生成随机数字。",
            "solve_done": "已在原生桌面应用中完成求解并保存。",
            "compare_done": "已在原生桌面应用中完成 FAST、BALANCED、STRONG 的对比。",
            "loaded_done": "已在原生桌面应用中加载保存记录。",
            "deleted_done": "已删除选中的记录。",
            "no_groups": "没有返回任何分组结果。",
            "no_compare": "暂无对比结果。",
            "no_saved_groups": "没有保存的分组结果。",
            "export_missing": "未找到导出文件。",
            "yes": "是",
            "no": "否",
            "run": "运行",
            "saved_run": "已保存记录",
            "profile": "档位",
            "result_groups": "结果组数",
            "strategy": "策略",
            "lower_bound": "下界估计",
            "runtime": "运行时间",
            "coverage_verified": "覆盖校验",
            "pruned_groups": "剪枝移除组数",
            "repair_improvements": "修复优化次数",
            "restarts_used": "重启次数",
            "candidate_groups": "候选组数量",
            "coverage_targets": "覆盖目标数量",
            "sampled_candidates": "是否使用采样候选",
            "exact_eligible": "是否允许精确搜索",
            "exact_attempted": "是否尝试精确搜索",
            "exact_succeeded": "精确搜索是否成功",
            "exact_note": "精确搜索说明",
            "export_file": "导出数据库文件",
            "storage_name": "存储名称",
            "created_at": "创建时间",
            "parameters_line": "参数",
            "mode": "模式",
            "numbers": "数字列表",
            "export_folder_line": "导出目录",
            "compare_rank_line": "{index}. {profile}",
            "compare_result_line": "结果组数：{count}",
            "compare_runtime_line": "运行时间：{runtime} ms",
            "compare_strategy_line": "策略：{strategy}",
            "compare_candidate_line": "候选组数量：{count}",
            "compare_lower_line": "下界估计：{value}",
            "compare_sampled_line": "采样候选：{value}",
            "compare_exact_line": "精确搜索成功：{value}",
            "input_error": "输入错误",
            "solve_error": "求解错误",
            "compare_error": "对比错误",
            "missing_run": "记录缺失",
            "missing_run_detail": "找不到你选中的这条记录。",
            "missing_run_delete": "无法删除你选中的这条记录。",
            "export_missing_title": "导出缺失",
            "export_missing_detail": "这条记录没有找到对应的导出文件。",
            "delete_title": "删除记录",
            "delete_confirm": "确定要删除这条记录及其导出文件吗？",
            "n_le_m": "n 必须小于或等于 m",
        },
    }

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.language_var = tk.StringVar(value="English")
        self.m_var = tk.StringVar(value="45")
        self.n_var = tk.StringVar(value="8")
        self.k_var = tk.StringVar(value="6")
        self.j_var = tk.StringVar(value="5")
        self.s_var = tk.StringVar(value="5")
        self.mode_var = tk.StringVar(value=CoverageMode.ONE.value)
        self.profile_var = tk.StringVar(value=SolverProfile.BALANCED.value)
        self.full_candidates_var = tk.BooleanVar(value=False)
        self.quota_var = tk.StringVar(value="4")
        self.status_var = tk.StringVar(value="")
        self._busy = False
        self._suppress_history_select = False
        self._task_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._worker_thread: threading.Thread | None = None

        initialize_database()

        self.root.geometry("1280x900")
        self.root.minsize(1120, 780)
        self.root.configure(bg="#eef0e8")

        self._configure_styles()
        self._build_ui()
        self._toggle_quota()
        self._apply_language()
        self.load_history()
        self.root.after(120, self._poll_background_tasks)

    def _lang(self) -> str:
        return "zh" if self.language_var.get() == "中文" else "en"

    def _t(self, key: str, **kwargs: object) -> str:
        value = self.TRANSLATIONS[self._lang()][key]
        return value.format(**kwargs) if kwargs else value

    def _yes_no(self, value: bool) -> str:
        return self._t("yes") if value else self._t("no")

    def _parameter_label_text(self, name: str) -> str:
        labels = {
            "m": "m (45-54)",
            "n": "n (7-25)",
            "k": "k (4-7)",
            "j": "j (s-k)",
            "s": "s (3-7)",
        }
        return labels[name]

    def _range_rule_text(self) -> str:
        if self._lang() == "zh":
            return "\u53c2\u6570\u89c4\u5219\uff1a45 <= m <= 54\uff0c7 <= n <= 25\uff0c4 <= k <= 7\uff0c3 <= s <= 7\uff0c\u4e14 s <= j <= k <= n <= m"
        return "Rule: 45 <= m <= 54, 7 <= n <= 25, 4 <= k <= 7, 3 <= s <= 7, and s <= j <= k <= n <= m"

    def _quota_label_text(self) -> str:
        if self._lang() == "zh":
            return "\u914d\u989d (>=1)"
        return "Quota (>=1)"

    def _numbers_label_text(self) -> str:
        if self._lang() == "zh":
            return "\u5df2\u9009\u6570\u5b57\uff08\u5fc5\u987b\u662f 1..m \u8303\u56f4\u5185\u7684 n \u4e2a\u4e0d\u91cd\u590d\u6570\u5b57\uff09"
        return "Selected numbers (exactly n unique values in 1..m)"

    def _background_status_text(self, task_kind: str) -> str:
        if task_kind == "solve":
            return "\u6b63\u5728\u540e\u53f0\u6c42\u89e3\uff0c\u754c\u9762\u4fdd\u6301\u54cd\u5e94..." if self._lang() == "zh" else "Solving in the background while the interface stays responsive..."
        return "\u6b63\u5728\u540e\u53f0\u6bd4\u8f83\u6863\u4f4d\uff0c\u754c\u9762\u4fdd\u6301\u54cd\u5e94..." if self._lang() == "zh" else "Comparing profiles in the background while the interface stays responsive..."

    def _busy_dialog(self) -> None:
        title = "\u6b63\u5728\u5904\u7406" if self._lang() == "zh" else "Working"
        detail = "\u5f53\u524d\u5df2\u6709\u4e00\u4e2a\u540e\u53f0\u4efb\u52a1\u5728\u8fd0\u884c\uff0c\u8bf7\u7a0d\u7b49\u5b8c\u6210\u540e\u518d\u64cd\u4f5c\u3002" if self._lang() == "zh" else "A background task is already running. Please wait until it finishes."
        messagebox.showinfo(title, detail)

    def _set_busy(self, busy: bool, status_text: str | None = None) -> None:
        self._busy = busy

        combo_state = "disabled" if busy else "readonly"
        entry_state = "disabled" if busy else "normal"
        list_state = "normal"
        button_state = "disabled" if busy else "normal"

        self.language_combo.configure(state=combo_state)
        self.mode_combo.configure(state=combo_state)
        self.profile_combo.configure(state=combo_state)
        self.full_candidates_check.configure(state="disabled" if busy else "normal")

        for entry in self.param_entries.values():
            entry.configure(state=entry_state)
        self.quota_entry.configure(state=entry_state)
        self.numbers_text.configure(state=entry_state)
        self.history_list.configure(state=list_state)

        self.random_button.configure(state=button_state)
        self.solve_button.configure(state=button_state)
        self.compare_button.configure(state=button_state)
        self.export_button.configure(state=button_state)
        self.delete_button.configure(state=button_state)

        if status_text is not None:
            self.status_var.set(status_text)

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        self.palette = {
            "bg": "#eef0e8",
            "panel": "#fbfbf7",
            "panel_alt": "#f5f1e8",
            "accent": "#b3542f",
            "accent_dark": "#1f6f78",
            "ink": "#24313d",
            "muted": "#68737c",
            "line": "#d6d3ca",
            "soft": "#ebe6da",
        }

        style.configure(".", background=self.palette["bg"], foreground=self.palette["ink"])
        style.configure("App.TFrame", background=self.palette["bg"])
        style.configure("Card.TFrame", background=self.palette["panel"], relief="flat")
        style.configure("HeaderCard.TFrame", background=self.palette["panel_alt"], relief="flat")
        style.configure(
            "Header.TLabel",
            background=self.palette["panel_alt"],
            foreground=self.palette["ink"],
            font=("Georgia", 22, "bold"),
        )
        style.configure(
            "Hero.TLabel",
            background=self.palette["panel_alt"],
            foreground=self.palette["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "SectionTitle.TLabel",
            background=self.palette["panel"],
            foreground=self.palette["ink"],
            font=("Georgia", 12, "bold"),
        )
        style.configure(
            "FieldLabel.TLabel",
            background=self.palette["panel"],
            foreground=self.palette["muted"],
            font=("Segoe UI", 9, "bold"),
        )
        style.configure(
            "Status.TLabel",
            background=self.palette["bg"],
            foreground=self.palette["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Hint.TLabel",
            background=self.palette["panel"],
            foreground=self.palette["muted"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "Primary.TButton",
            background=self.palette["accent"],
            foreground="white",
            padding=(14, 9),
            borderwidth=0,
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#c96a44"), ("pressed", "#9d4a29")],
            foreground=[("active", "white"), ("pressed", "white")],
        )
        style.configure(
            "Secondary.TButton",
            background=self.palette["soft"],
            foreground=self.palette["ink"],
            padding=(12, 9),
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#e1d8c6"), ("pressed", "#d3c5ae")],
            foreground=[("active", self.palette["ink"]), ("pressed", self.palette["ink"])],
        )
        style.configure(
            "App.TLabelframe",
            background=self.palette["panel"],
            foreground=self.palette["ink"],
            bordercolor=self.palette["line"],
            borderwidth=1,
            relief="solid",
            padding=12,
        )
        style.configure(
            "App.TLabelframe.Label",
            background=self.palette["panel"],
            foreground=self.palette["ink"],
            font=("Georgia", 12, "bold"),
        )
        style.configure(
            "App.TNotebook",
            background=self.palette["panel"],
            borderwidth=0,
            tabmargins=(0, 0, 0, 0),
        )
        style.configure(
            "App.TNotebook.Tab",
            background=self.palette["soft"],
            foreground=self.palette["ink"],
            padding=(14, 8),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "App.TNotebook.Tab",
            background=[("selected", self.palette["accent_dark"]), ("active", "#d8e7e8")],
            foreground=[("selected", "white"), ("active", self.palette["ink"])],
        )
        style.configure(
            "Accent.TCombobox",
            fieldbackground="white",
            background=self.palette["panel"],
            foreground=self.palette["ink"],
            arrowcolor=self.palette["accent_dark"],
        )

    def _create_text_widget(self, parent: tk.Widget, *, font: tuple[str, int], height: int) -> tk.Text:
        widget = tk.Text(
            parent,
            height=height,
            wrap="word",
            bg="white",
            fg=self.palette["ink"],
            insertbackground=self.palette["ink"],
            relief="flat",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground=self.palette["line"],
            highlightcolor=self.palette["accent_dark"],
            padx=10,
            pady=10,
            font=font,
        )
        widget.configure(state="disabled")
        return widget

    def _build_ui(self) -> None:
        self.wrapper = ttk.Frame(self.root, padding=18, style="App.TFrame")
        self.wrapper.pack(fill="both", expand=True)

        self.header_card = ttk.Frame(self.wrapper, padding=(18, 16), style="HeaderCard.TFrame")
        self.header_card.pack(fill="x")

        title_block = ttk.Frame(self.header_card, style="HeaderCard.TFrame")
        title_block.pack(side="left", fill="x", expand=True)
        self.header_title_label = ttk.Label(title_block, style="Header.TLabel")
        self.header_title_label.pack(anchor="w")

        language_block = ttk.Frame(self.header_card, style="HeaderCard.TFrame")
        language_block.pack(side="right", anchor="ne")
        self.language_label = ttk.Label(language_block, style="FieldLabel.TLabel", background=self.palette["panel_alt"])
        self.language_label.pack(anchor="e", pady=(2, 6))
        self.language_combo = ttk.Combobox(
            language_block,
            textvariable=self.language_var,
            values=["English", "中文"],
            state="readonly",
            width=12,
            style="Accent.TCombobox",
        )
        self.language_combo.pack(anchor="e")
        self.language_combo.bind("<<ComboboxSelected>>", lambda _event: self._apply_language())

        self.main = ttk.PanedWindow(self.wrapper, orient="horizontal")
        self.main.pack(fill="both", expand=True, pady=(16, 0))

        self.left = ttk.Frame(self.main, padding=4, style="App.TFrame")
        self.right = ttk.Frame(self.main, padding=4, style="App.TFrame")
        self.main.add(self.left, weight=3)
        self.main.add(self.right, weight=2)

        self._build_controls(self.left)
        self._build_results(self.left)
        self._build_history(self.right)

        self.footer = ttk.Frame(self.wrapper, style="App.TFrame")
        self.footer.pack(fill="x", pady=(10, 0))
        self.footer_status = ttk.Label(self.footer, textvariable=self.status_var, style="Status.TLabel")
        self.footer_status.pack(anchor="w")

    def _build_controls(self, parent: ttk.Frame) -> None:
        self.controls_section = ttk.LabelFrame(parent, padding=14, style="App.TLabelframe")
        self.controls_section.pack(fill="x")

        self.param_grid = ttk.Frame(self.controls_section, style="Card.TFrame")
        self.param_grid.pack(fill="x")

        self.param_labels: dict[str, ttk.Label] = {}
        self.param_entries: dict[str, ttk.Entry] = {}
        fields = [
            ("m", self.m_var),
            ("n", self.n_var),
            ("k", self.k_var),
            ("j", self.j_var),
            ("s", self.s_var),
        ]
        for index, (label_key, variable) in enumerate(fields):
            row = index // 3
            column = index % 3
            field_frame = ttk.Frame(self.param_grid, style="Card.TFrame")
            field_frame.grid(row=row, column=column, padx=8, pady=8, sticky="ew")
            label = ttk.Label(field_frame, text=label_key, style="FieldLabel.TLabel")
            label.pack(anchor="w")
            entry = ttk.Entry(field_frame, textvariable=variable, font=("Segoe UI", 11))
            entry.pack(fill="x", pady=(4, 0), ipady=5)
            self.param_labels[label_key] = label
            self.param_entries[label_key] = entry

        for column in range(3):
            self.param_grid.columnconfigure(column, weight=1)

        self.range_rule_label = ttk.Label(
            self.controls_section,
            style="Hint.TLabel",
            wraplength=760,
            justify="left",
        )
        self.range_rule_label.pack(anchor="w", padx=8, pady=(2, 8))

        self.selector_row = ttk.Frame(self.controls_section, style="Card.TFrame")
        self.selector_row.pack(fill="x", pady=(10, 0))

        self.mode_label = ttk.Label(self.selector_row, style="FieldLabel.TLabel")
        self.mode_label.grid(row=0, column=0, sticky="w", padx=8)
        self.mode_combo = ttk.Combobox(
            self.selector_row,
            textvariable=self.mode_var,
            values=[mode.value for mode in CoverageMode],
            state="readonly",
            style="Accent.TCombobox",
            font=("Segoe UI", 10),
        )
        self.mode_combo.grid(row=1, column=0, sticky="ew", padx=8, pady=(4, 0))
        self.mode_var.trace_add("write", lambda *_: self._toggle_quota())

        self.profile_label = ttk.Label(self.selector_row, style="FieldLabel.TLabel")
        self.profile_label.grid(row=0, column=1, sticky="w", padx=8)
        self.profile_combo = ttk.Combobox(
            self.selector_row,
            textvariable=self.profile_var,
            values=[profile.value for profile in SolverProfile],
            state="readonly",
            style="Accent.TCombobox",
            font=("Segoe UI", 10),
        )
        self.profile_combo.grid(row=1, column=1, sticky="ew", padx=8, pady=(4, 0))
        self.full_candidates_check = ttk.Checkbutton(
            self.selector_row,
            variable=self.full_candidates_var,
            style="TCheckbutton",
        )
        self.full_candidates_check.grid(row=2, column=1, sticky="w", padx=8, pady=(8, 0))

        self.quota_frame = ttk.Frame(self.selector_row, style="Card.TFrame")
        self.quota_frame.grid(row=0, column=2, rowspan=2, sticky="ew", padx=8)
        self.quota_label = ttk.Label(self.quota_frame, style="FieldLabel.TLabel")
        self.quota_label.pack(anchor="w")
        self.quota_entry = ttk.Entry(self.quota_frame, textvariable=self.quota_var, font=("Segoe UI", 11))
        self.quota_entry.pack(fill="x", pady=(4, 0), ipady=5)

        for column in range(3):
            self.selector_row.columnconfigure(column, weight=1)

        self.text_frame = ttk.Frame(self.controls_section, style="Card.TFrame")
        self.text_frame.pack(fill="x", pady=(12, 0))
        self.numbers_label = ttk.Label(self.text_frame, style="FieldLabel.TLabel")
        self.numbers_label.pack(anchor="w")
        self.numbers_text = tk.Text(
            self.text_frame,
            height=4,
            wrap="word",
            font=("Consolas", 11),
            bg="white",
            fg=self.palette["ink"],
            insertbackground=self.palette["ink"],
            relief="flat",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground=self.palette["line"],
            highlightcolor=self.palette["accent_dark"],
            padx=10,
            pady=10,
        )
        self.numbers_text.pack(fill="x", pady=(6, 0))

        self.buttons_row = ttk.Frame(self.controls_section, style="Card.TFrame")
        self.buttons_row.pack(fill="x", pady=(14, 0))
        self.random_button = ttk.Button(self.buttons_row, style="Secondary.TButton", command=self.random_numbers)
        self.random_button.pack(side="left", padx=(0, 10))
        self.solve_button = ttk.Button(self.buttons_row, style="Primary.TButton", command=self.solve_and_save)
        self.solve_button.pack(side="left", padx=(0, 10))
        self.compare_button = ttk.Button(self.buttons_row, style="Secondary.TButton", command=self.compare_profiles_ui)
        self.compare_button.pack(side="left")

    def _build_results(self, parent: ttk.Frame) -> None:
        self.result_section = ttk.LabelFrame(parent, padding=14, style="App.TLabelframe")
        self.result_section.pack(fill="both", expand=True, pady=(14, 0))

        self.result_notebook = ttk.Notebook(self.result_section, style="App.TNotebook")
        self.result_notebook.pack(fill="both", expand=True)

        self.summary_tab = ttk.Frame(self.result_notebook, padding=4, style="Card.TFrame")
        self.groups_tab = ttk.Frame(self.result_notebook, padding=4, style="Card.TFrame")
        self.compare_tab = ttk.Frame(self.result_notebook, padding=4, style="Card.TFrame")

        self.result_notebook.add(self.summary_tab, text="")
        self.result_notebook.add(self.groups_tab, text="")
        self.result_notebook.add(self.compare_tab, text="")

        self.summary_text = self._create_text_widget(self.summary_tab, font=("Segoe UI", 10), height=20)
        self.summary_text.pack(fill="both", expand=True)

        self.groups_text = self._create_text_widget(self.groups_tab, font=("Consolas", 10), height=22)
        self.groups_text.pack(fill="both", expand=True)

        self.compare_text = self._create_text_widget(self.compare_tab, font=("Segoe UI", 10), height=22)
        self.compare_text.pack(fill="both", expand=True)

    def _build_history(self, parent: ttk.Frame) -> None:
        self.history_section = ttk.LabelFrame(parent, padding=14, style="App.TLabelframe")
        self.history_section.pack(fill="both", expand=True)

        list_frame = ttk.Frame(self.history_section, style="Card.TFrame")
        list_frame.pack(fill="both", expand=True)

        self.history_list = tk.Listbox(
            list_frame,
            height=24,
            font=("Segoe UI", 10),
            bg="white",
            fg=self.palette["ink"],
            relief="flat",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground=self.palette["line"],
            highlightcolor=self.palette["accent_dark"],
            selectbackground="#dce8ea",
            selectforeground=self.palette["ink"],
        )
        self.history_list.pack(fill="both", expand=True)
        self.history_list.bind(
            "<<ListboxSelect>>",
            lambda _event: None if self._suppress_history_select else self.view_selected_run(),
        )

        self.history_actions = ttk.Frame(self.history_section, style="Card.TFrame")
        self.history_actions.pack(fill="x", pady=(12, 0))
        self.export_button = ttk.Button(self.history_actions, style="Secondary.TButton", command=self.open_export_folder)
        self.export_button.pack(side="left", padx=(0, 8))
        self.delete_button = ttk.Button(self.history_actions, style="Primary.TButton", command=self.delete_selected_run)
        self.delete_button.pack(side="left")

        self.history_items: list[int] = []

    def _apply_language(self) -> None:
        self.root.title(self._t("window_title"))
        self.header_title_label.configure(text=self._t("header_title"))
        self.language_label.configure(text=self._t("language"))
        self.controls_section.configure(text=self._t("parameters"))
        self.result_section.configure(text=self._t("current_result"))
        self.history_section.configure(text=self._t("saved_runs"))
        for key, label in self.param_labels.items():
            label.configure(text=self._parameter_label_text(key))
        self.range_rule_label.configure(text=self._range_rule_text())

        self.mode_label.configure(text=self._t("coverage_mode"))
        self.profile_label.configure(text=self._t("solver_profile"))
        self.full_candidates_check.configure(text=self._t("full_candidates"))
        self.quota_label.configure(text=self._quota_label_text())
        self.numbers_label.configure(text=self._numbers_label_text())

        self.random_button.configure(text=self._t("random_button"))
        self.solve_button.configure(text=self._t("solve_button"))
        self.compare_button.configure(text=self._t("compare_button"))
        self.export_button.configure(text=self._t("open_export_button"))
        self.delete_button.configure(text=self._t("delete_button"))

        self.result_notebook.tab(0, text=self._t("summary_tab"))
        self.result_notebook.tab(1, text=self._t("groups_tab"))
        self.result_notebook.tab(2, text=self._t("compare_tab"))

        self.status_var.set(self._t("native_ready"))
        self._refresh_history_text()

    def _toggle_quota(self) -> None:
        if self.mode_var.get() == CoverageMode.AT_LEAST_T.value:
            self.quota_frame.grid()
        else:
            self.quota_frame.grid_remove()

    def _set_text_widget(self, widget: tk.Text, content: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    def _start_background_task(self, task_kind: str, request: SolveRequest) -> None:
        if self._busy:
            self._busy_dialog()
            return
        self._set_busy(True, self._background_status_text(task_kind))
        self._worker_thread = threading.Thread(
            target=self._run_background_task,
            args=(task_kind, request),
            daemon=True,
        )
        self._worker_thread.start()

    def _run_background_task(self, task_kind: str, request: SolveRequest) -> None:
        try:
            if task_kind == "solve":
                result = solve_request(request)
                self._task_queue.put(("solve_success", (result, request)))
                return

            entries = compare_profiles(request)
            self._task_queue.put(("compare_success", entries))
        except Exception as exc:  # noqa: BLE001
            self._task_queue.put(("task_error", (task_kind, str(exc))))

    def _poll_background_tasks(self) -> None:
        try:
            while True:
                event_name, payload = self._task_queue.get_nowait()
                if event_name == "solve_success":
                    self._finish_solve_task(payload)
                elif event_name == "compare_success":
                    self._finish_compare_task(payload)
                elif event_name == "task_error":
                    self._finish_task_error(payload)
        except queue.Empty:
            pass
        self.root.after(120, self._poll_background_tasks)

    def _finish_solve_task(self, payload: object) -> None:
        result, request = payload
        if not result.verification.is_valid:
            self._set_text_widget(
                self.summary_text,
                "\n".join(self._build_invalid_result_lines(result)),
            )
            self._set_text_widget(
                self.groups_text,
                "\n".join(
                    f"{self._t('groups')} {index + 1}: {', '.join(str(value) for value in group)}"
                    for index, group in enumerate(result.groups)
                )
                or self._t("no_groups"),
            )
            self._worker_thread = None
            self._set_busy(False)
            self.result_notebook.select(self.summary_tab)
            messagebox.showwarning(
                "Coverage validation failed" if self._lang() == "en" else "覆盖验证失败",
                (
                    "The result did not pass full coverage verification, so it was not saved."
                    if self._lang() == "en"
                    else "这个结果没有通过完整覆盖验证，所以没有保存到右侧记录。"
                ),
            )
            self.status_var.set(self._t("native_ready"))
            return

        try:
            run_id, storage_name = save_run(request, result.groups)
        except Exception as exc:  # noqa: BLE001
            self._worker_thread = None
            self._set_busy(False)
            messagebox.showerror(self._t("solve_error"), str(exc))
            self.status_var.set(self._t("native_ready"))
            return

        mode_value = request.mode.value
        result.metadata.storage_name = storage_name
        self._set_text_widget(
            self.summary_text,
            "\n".join(self._build_summary_lines(run_id, result.metadata, len(result.groups), storage_name)),
        )
        self._set_text_widget(
            self.groups_text,
            "\n".join(
                f"{self._t('groups')} {index + 1}: {', '.join(str(value) for value in group)}"
                for index, group in enumerate(result.groups)
            )
            or self._t("no_groups"),
        )
        self._worker_thread = None
        self._set_busy(False)
        self._show_saved_run_now(
            run_id=run_id,
            storage_name=storage_name,
            mode_value=mode_value,
            result_count=len(result.groups),
        )
        self.result_notebook.select(self.summary_tab)
        self.status_var.set(self._t("solve_done"))

    def _build_invalid_result_lines(self, result: object) -> list[str]:
        verification = result.verification
        metadata = result.metadata
        if self._lang() == "en":
            return [
                "Result was not saved.",
                f"{self._t('profile')}: {metadata.profile}",
                f"{self._t('result_groups')}: {len(result.groups)}",
                f"{self._t('strategy')}: {metadata.strategy}",
                f"{self._t('lower_bound')}: {metadata.lower_bound}",
                f"{self._t('runtime')}: {metadata.runtime_ms} ms",
                f"{self._t('coverage_verified')}: No",
                f"{self._t('candidate_groups')}: {metadata.candidate_count}",
                f"{self._t('coverage_targets')}: {metadata.target_count}",
                f"{self._t('sampled_candidates')}: {self._yes_no(metadata.sampled_candidates)}",
                f"Failed j-groups: {verification.failed_j_group_count}",
                f"Coverage rate: {verification.coverage_rate}",
            ]
        return [
            "结果未保存。",
            f"{self._t('profile')}: {metadata.profile}",
            f"{self._t('result_groups')}: {len(result.groups)}",
            f"{self._t('strategy')}: {metadata.strategy}",
            f"{self._t('lower_bound')}: {metadata.lower_bound}",
            f"{self._t('runtime')}: {metadata.runtime_ms} ms",
            f"{self._t('coverage_verified')}: 否",
            f"{self._t('candidate_groups')}: {metadata.candidate_count}",
            f"{self._t('coverage_targets')}: {metadata.target_count}",
            f"{self._t('sampled_candidates')}: {self._yes_no(metadata.sampled_candidates)}",
            f"失败 j 组合数: {verification.failed_j_group_count}",
            f"覆盖率: {verification.coverage_rate}",
        ]

    def _finish_compare_task(self, payload: object) -> None:
        entries = payload
        lines: list[str] = []
        for index, entry in enumerate(entries, start=1):
            lines.extend(
                [
                    self._t("compare_rank_line", index=index, profile=entry.profile),
                    f"   {self._t('compare_result_line', count=entry.result_count)}",
                    f"   {self._t('compare_runtime_line', runtime=entry.metadata.runtime_ms)}",
                    f"   {self._t('compare_strategy_line', strategy=entry.metadata.strategy)}",
                    f"   {self._t('compare_candidate_line', count=entry.metadata.candidate_count)}",
                    f"   {self._t('compare_lower_line', value=entry.metadata.lower_bound)}",
                    f"   {self._t('compare_sampled_line', value=self._yes_no(entry.metadata.sampled_candidates))}",
                    f"   {self._t('compare_exact_line', value=self._yes_no(entry.metadata.exact_succeeded))}",
                    "",
                ]
            )
        self._set_text_widget(self.compare_text, "\n".join(lines).strip() or self._t("no_compare"))
        self.result_notebook.select(self.compare_tab)
        self._worker_thread = None
        self._set_busy(False)
        self.status_var.set(self._t("compare_done"))

    def _finish_task_error(self, payload: object) -> None:
        task_kind, message = payload
        self._worker_thread = None
        self._set_busy(False)
        title = self._t("solve_error") if task_kind == "solve" else self._t("compare_error")
        messagebox.showerror(title, message)
        self.status_var.set(self._t("native_ready"))

    def _parse_request(self, profile_override: str | None = None) -> SolveRequest:
        numbers = [
            int(part)
            for part in self.numbers_text.get("1.0", "end").replace(",", " ").split()
            if part.strip()
        ]
        mode = CoverageMode(self.mode_var.get())
        quota = int(self.quota_var.get()) if mode == CoverageMode.AT_LEAST_T else None
        return SolveRequest(
            m=int(self.m_var.get()),
            n=int(self.n_var.get()),
            k=int(self.k_var.get()),
            j=int(self.j_var.get()),
            s=int(self.s_var.get()),
            mode=mode,
            profile=SolverProfile(profile_override or self.profile_var.get()),
            quota=quota,
            numbers=numbers,
            allow_exact=True,
            force_full_candidates=bool(self.full_candidates_var.get()),
        )

    def random_numbers(self) -> None:
        try:
            m = int(self.m_var.get())
            n = int(self.n_var.get())
            if n > m:
                raise ValueError(self._t("n_le_m"))
            numbers = sorted(random.sample(range(1, m + 1), n))
            self.numbers_text.delete("1.0", "end")
            self.numbers_text.insert("1.0", ", ".join(str(value) for value in numbers))
            self.status_var.set(self._t("random_done"))
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self._t("input_error"), str(exc))

    def _build_summary_lines(self, run_id: int, metadata: object, result_count: int, storage_name: str) -> list[str]:
        return [
            f"{self._t('run')} #{run_id}",
            f"{self._t('profile')}: {metadata.profile}",
            f"{self._t('result_groups')}: {result_count}",
            f"{self._t('strategy')}: {metadata.strategy}",
            f"{self._t('lower_bound')}: {metadata.lower_bound}",
            f"{self._t('runtime')}: {metadata.runtime_ms} ms",
            f"{self._t('coverage_verified')}: {self._yes_no(metadata.coverage_verified)}",
            f"{self._t('pruned_groups')}: {metadata.pruned_groups}",
            f"{self._t('repair_improvements')}: {metadata.repair_improvements}",
            f"{self._t('restarts_used')}: {metadata.restart_count}",
            f"{self._t('candidate_groups')}: {metadata.candidate_count}",
            f"{self._t('coverage_targets')}: {metadata.target_count}",
            f"{self._t('sampled_candidates')}: {self._yes_no(metadata.sampled_candidates)}",
            f"{self._t('exact_eligible')}: {self._yes_no(metadata.exact_eligible)}",
            f"{self._t('exact_attempted')}: {self._yes_no(metadata.exact_attempted)}",
            f"{self._t('exact_succeeded')}: {self._yes_no(metadata.exact_succeeded)}",
            f"{self._t('exact_note')}: {metadata.exact_skip_reason or '-'}",
            f"{self._t('export_file')}: {storage_name}.db",
        ]

    def solve_and_save(self) -> None:
        try:
            request = self._parse_request()
            self._start_background_task("solve", request)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self._t("solve_error"), str(exc))

    def compare_profiles_ui(self) -> None:
        try:
            request = self._parse_request()
            self._start_background_task("compare", request)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self._t("compare_error"), str(exc))

    def _refresh_history_text(self, preferred_run_id: int | None = None) -> None:
        current_selection = self.history_list.curselection()
        selected_run_id = preferred_run_id or (self.history_items[current_selection[0]] if current_selection else None)
        runs = list_runs()
        self.history_items = [run.run_id for run in runs]
        previous_state = str(self.history_list.cget("state"))
        self._suppress_history_select = True
        self.history_list.configure(state="normal")
        try:
            self.history_list.delete(0, "end")
            selected_index = None
            for index, run in enumerate(runs):
                row_text = f"#{run.run_id} | {run.storage_name} | {run.mode} | {run.result_count} {self._t('groups')}"
                self.history_list.insert("end", row_text)
                if run.run_id == selected_run_id:
                    selected_index = index
            if selected_index is None and runs:
                selected_index = 0
            if selected_index is not None:
                self.history_list.selection_clear(0, "end")
                self.history_list.selection_set(selected_index)
                self.history_list.activate(selected_index)
                self.history_list.see(selected_index)
            self.history_list.update_idletasks()
        finally:
            self.history_list.configure(state=previous_state)
            self._suppress_history_select = False

    def _prepend_history_row(self, run_id: int, storage_name: str, mode_value: str, result_count: int) -> None:
        previous_state = str(self.history_list.cget("state"))
        self._suppress_history_select = True
        self.history_list.configure(state="normal")
        try:
            if run_id in self.history_items:
                existing_index = self.history_items.index(run_id)
                self.history_items.pop(existing_index)
                self.history_list.delete(existing_index)
            row_text = f"#{run_id} | {storage_name} | {mode_value} | {result_count} {self._t('groups')}"
            self.history_items.insert(0, run_id)
            self.history_list.insert(0, row_text)
            self.history_list.selection_clear(0, "end")
            self.history_list.selection_set(0)
            self.history_list.activate(0)
            self.history_list.see(0)
            self.history_list.update_idletasks()
        finally:
            self.history_list.configure(state=previous_state)
            self._suppress_history_select = False

    def _show_saved_run_now(self, run_id: int, storage_name: str, mode_value: str, result_count: int) -> None:
        runs = list_runs()
        seen_run_ids = {run.run_id for run in runs}
        rows = [
            (run.run_id, run.storage_name, run.mode, run.result_count)
            for run in runs
            if run.run_id != run_id
        ]
        rows.insert(0, (run_id, storage_name, mode_value, result_count))
        if run_id not in seen_run_ids:
            self.status_var.set(f"{self._t('solve_done')} Saved run is visible; database refresh will catch up.")

        previous_state = str(self.history_list.cget("state"))
        self._suppress_history_select = True
        self.history_list.configure(state="normal")
        try:
            self.history_items = [row[0] for row in rows]
            self.history_list.delete(0, "end")
            for row_run_id, row_storage_name, row_mode, row_result_count in rows:
                row_text = f"#{row_run_id} | {row_storage_name} | {row_mode} | {row_result_count} {self._t('groups')}"
                self.history_list.insert("end", row_text)
            self.history_list.selection_clear(0, "end")
            self.history_list.selection_set(0)
            self.history_list.activate(0)
            self.history_list.see(0)
            self.history_list.update_idletasks()
        finally:
            self.history_list.configure(state=previous_state)
            self._suppress_history_select = False

    def load_history(self, preferred_run_id: int | None = None, view_selected: bool = True) -> None:
        self._refresh_history_text(preferred_run_id=preferred_run_id)
        if self.history_items and view_selected:
            self.view_selected_run()

    def _selected_run_id(self) -> int | None:
        selection = self.history_list.curselection()
        if not selection:
            return None
        return self.history_items[selection[0]]

    def _require_selected_run_id(self) -> int | None:
        run_id = self._selected_run_id()
        if run_id is not None:
            return run_id
        if self.history_items:
            self.history_list.selection_clear(0, "end")
            self.history_list.selection_set(0)
            self.history_list.activate(0)
            self.history_list.see(0)
            return self._selected_run_id()
        title = "未选择记录" if self._lang() == "zh" else "No Selection"
        detail = "请先在右侧历史记录中选择一条结果。" if self._lang() == "zh" else "Please select a saved run first."
        messagebox.showinfo(title, detail)
        return None

    def view_selected_run(self) -> None:
        run_id = self._require_selected_run_id()
        if run_id is None:
            return
        run = get_run(run_id)
        if run is None:
            messagebox.showwarning(self._t("missing_run"), self._t("missing_run_detail"))
            self.load_history()
            return

        summary_lines = [
            f"{self._t('saved_run')} #{run.run_id}",
            f"{self._t('storage_name')}: {run.storage_name}",
            f"{self._t('created_at')}: {run.created_at}",
            f"{self._t('parameters_line')}: m={run.m}, n={run.n}, k={run.k}, j={run.j}, s={run.s}",
            f"{self._t('mode')}: {run.mode}",
            f"{self._t('result_groups')}: {run.result_count}",
            f"{self._t('numbers')}: {', '.join(str(value) for value in run.numbers)}",
        ]
        self._set_text_widget(self.summary_text, "\n".join(summary_lines))
        self._set_text_widget(
            self.groups_text,
            "\n".join(
                f"{self._t('groups')} {index + 1}: {', '.join(str(value) for value in group)}"
                for index, group in enumerate(run.groups)
            )
            or self._t("no_saved_groups"),
        )
        export_path = get_export_path(run.run_id)
        compare_message = (
            f"{self._t('export_folder_line')}: {Path(export_path).parent}" if export_path else self._t("export_missing")
        )
        self._set_text_widget(self.compare_text, compare_message)
        self.status_var.set(self._t("loaded_done"))
        self.result_notebook.select(self.summary_tab)

    def open_export_folder(self) -> None:
        run_id = self._require_selected_run_id()
        if run_id is None:
            return
        export_path = get_export_path(run_id)
        if export_path is None:
            messagebox.showwarning(self._t("export_missing_title"), self._t("export_missing_detail"))
            return
        Path(export_path).parent.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(Path(export_path).parent)  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self._t("export_missing_title"), str(exc))

    def delete_selected_run(self) -> None:
        run_id = self._require_selected_run_id()
        if run_id is None:
            return
        if not messagebox.askyesno(self._t("delete_title"), self._t("delete_confirm")):
            return
        if delete_run(run_id):
            self.load_history()
            self.status_var.set(self._t("deleted_done"))
        else:
            messagebox.showwarning(self._t("missing_run"), self._t("missing_run_delete"))


def main() -> None:
    root = tk.Tk()
    DesktopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
