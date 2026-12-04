"""Desktop route planner. Run with `python app.py`."""

import tkinter as tk
from tkinter import font, ttk

from routing import DEMO_GRADE_LIMIT, exclusion, load_campus, shortest_route


INK = '#17303a'
MUTED = '#4d6771'
NAVY = '#152f39'
PAPER = '#f3f6f3'
WHITE = '#ffffff'
MAP = '#e9f0e7'
GRID = '#dde7dc'
LINE = '#9aac9d'
TEAL = '#07665d'
BLUE = '#086e98'
ORANGE = '#9f5b26'
RED = '#a74642'
BLOCKED = '#f8e8dc'


class CampusPaths:
    def __init__(self, root, campus):
        self.root = root
        self.campus = campus
        self.node_by_name = {node.name: node.id for node in campus.landmarks.values()}
        self.closure_by_label = {'None': None, **{path.closure_label: path.id for path in campus.paths.values()
                                                 if path.closure_label}}
        self.start = tk.StringVar(value='Main Gate')
        self.finish = tk.StringVar(value='Library')
        self.mode = tk.StringVar(value='Step-free')
        self.algorithm = tk.StringVar(value='A*')
        self.closure = tk.StringVar(value='None')
        self.explored = tk.BooleanVar(value=False)
        self.route = None
        self.pins = {}
        self.family = font.nametofont('TkDefaultFont').actual('family')
        root.title('CampusPaths | Westbridge Campus')
        root.configure(bg=PAPER)
        root.geometry('1140x760')
        root.minsize(990, 720)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.build()
        for setting in (self.start, self.finish, self.mode, self.algorithm, self.closure):
            setting.trace_add('write', self.mark_pending)
        root.bind('<Return>', self.plan)
        self.plan()

    def label(self, parent, text='', size=11, *, color=INK, bg=WHITE, bold=False, **kwargs):
        return tk.Label(parent, text=text, font=(self.family, size, 'bold' if bold else 'normal'),
                        fg=color, bg=bg, anchor='w', **kwargs)

    def build(self):
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('Field.TCombobox', padding=6, font=(self.family, 11), fieldbackground=WHITE,
                        background=PAPER, bordercolor='#bdcac5', foreground=INK, arrowsize=13)
        style.map('Field.TCombobox', fieldbackground=[('readonly', WHITE)],
                  foreground=[('readonly', INK)], selectbackground=[('readonly', WHITE)],
                  selectforeground=[('readonly', INK)])
        style.configure('Primary.TButton', background=TEAL, foreground=WHITE, padding=(10, 8),
                        font=(self.family, 11, 'bold'), borderwidth=0)
        style.map('Primary.TButton', background=[('active', '#07564f'), ('pressed', '#093c37')])
        style.configure('Quiet.TButton', background='#edf3ef', foreground=INK, padding=(9, 6), borderwidth=0)
        style.map('Quiet.TButton', background=[('active', '#dcece3')])
        style.configure('Display.TCheckbutton', background=WHITE, foreground=INK)
        style.map('Display.TCheckbutton', background=[('active', WHITE)])
        style.configure('Steps.Treeview', background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=26)
        style.configure('Steps.Treeview.Heading', background='#edf3ef', foreground=INK,
                        font=(self.family, 9, 'bold'))

        header = tk.Frame(self.root, bg=NAVY, padx=25, pady=13)
        header.grid(row=0, column=0, sticky='ew')
        header.columnconfigure(0, weight=1)
        self.label(header, 'CampusPaths', 23, color=WHITE, bg=NAVY, bold=True).grid(sticky='w')
        self.label(header, 'WESTBRIDGE CAMPUS  /  FICTIONAL MAP', 9, color='#b8ded1', bg=NAVY,
                   bold=True).grid(row=0, column=1, sticky='e')

        content = tk.Frame(self.root, bg=PAPER, padx=17, pady=15)
        content.grid(row=1, column=0, sticky='nsew')
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)
        panel = tk.Frame(content, bg=WHITE, padx=16, pady=13, highlightthickness=1, highlightbackground='#d6e3da')
        panel.grid(row=0, column=0, padx=(0, 13), sticky='ns')
        panel.columnconfigure(0, weight=1)
        self.label(panel, 'Plan a route', 16, bold=True).grid(row=0, sticky='w', pady=(0, 3))

        def field(index, title, variable, values):
            self.label(panel, title, 10, color=MUTED, bold=True).grid(row=index, sticky='w', pady=(8, 3))
            box = ttk.Combobox(panel, textvariable=variable, values=values, state='readonly', width=26,
                               style='Field.TCombobox', font=(self.family, 11))
            box.grid(row=index + 1, sticky='ew')
            return box

        places = tuple(sorted(self.node_by_name))
        self.start_box = field(1, 'From', self.start, places)
        self.finish_box = field(3, 'To', self.finish, places)
        self.mode_box = field(5, 'Path preference', self.mode, ('Step-free', 'Shortest'))
        self.algorithm_box = field(7, 'Search algorithm', self.algorithm, ('A*', 'Dijkstra'))
        self.closure_box = field(9, 'Simulate a closure', self.closure, tuple(self.closure_by_label))
        self.find_button = ttk.Button(panel, text='Find route', style='Primary.TButton', command=self.plan)
        self.find_button.grid(row=11, sticky='ew', pady=(13, 6))

        actions = tk.Frame(panel, bg=WHITE)
        actions.grid(row=12, sticky='ew')
        actions.columnconfigure((0, 1), weight=1, uniform='actions')
        ttk.Button(actions, text='Swap', style='Quiet.TButton', command=self.swap).grid(row=0, column=0, sticky='ew', padx=(0, 3))
        ttk.Button(actions, text='Reset', style='Quiet.TButton', command=self.reset).grid(row=0, column=1, sticky='ew', padx=(3, 0))
        ttk.Checkbutton(panel, text='Show explored landmarks', variable=self.explored,
                        command=self.draw_map, style='Display.TCheckbutton').grid(row=13, sticky='w', pady=(12, 4))
        self.label(panel, f'Step-free excludes stairs, unknown\ngrades and grades above {DEMO_GRADE_LIMIT}%.', 9,
                   color=MUTED, justify='left').grid(row=14, sticky='w', pady=(3, 0))

        main = tk.Frame(content, bg=WHITE, highlightthickness=1, highlightbackground='#d6e3da')
        main.grid(row=0, column=1, sticky='nsew')
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)
        map_header = tk.Frame(main, bg=WHITE, padx=15, pady=7)
        map_header.grid(row=0, sticky='ew')
        map_header.columnconfigure(0, weight=1)
        self.label(map_header, 'Campus map', 13, bold=True).grid(sticky='w')
        self.label(map_header, 'Click a landmark to set your destination', 9, color=MUTED).grid(row=0, column=1, sticky='e')
        self.canvas = tk.Canvas(main, bg=MAP, highlightthickness=0, height=350)
        self.canvas.grid(row=1, sticky='nsew')
        self.canvas.bind('<Configure>', self.draw_map)
        legend = tk.Frame(main, bg=WHITE, padx=14, pady=6)
        legend.grid(row=2, sticky='ew')
        for name, color in [('Route', BLUE), ('Open path', '#687f6c'), ('Excluded', ORANGE), ('Closed', RED)]:
            self.label(legend, '━', 10, color=color, bold=True).pack(side='left')
            self.label(legend, name, 9, color=MUTED, padx=5).pack(side='left', padx=(0, 9))

        summary = tk.Frame(main, bg=WHITE, padx=14, pady=6)
        summary.grid(row=3, sticky='ew')
        summary.columnconfigure(0, weight=1)
        self.summary = self.label(summary, size=13, bold=True)
        self.summary.grid(row=0, sticky='w')
        self.status = self.label(summary, size=9, color=MUTED, wraplength=610, justify='left')
        self.status.grid(row=1, sticky='w', pady=(2, 0))
        table = tk.Frame(main, bg=WHITE, padx=14, pady=7)
        table.grid(row=4, sticky='ew')
        table.columnconfigure(0, weight=1)
        self.segments = ttk.Treeview(table, columns=('from', 'to', 'type', 'distance'),
                                     show='headings', height=3, style='Steps.Treeview')
        for col, title, width in [('from', 'From', 160), ('to', 'To', 160), ('type', 'Path / grade', 140), ('distance', 'Distance', 88)]:
            self.segments.heading(col, text=title, anchor='w')
            self.segments.column(col, width=width, minwidth=75, anchor='w', stretch=col in ('from', 'to'))
        scroll = ttk.Scrollbar(table, orient='vertical', command=self.segments.yview)
        self.segments.configure(yscrollcommand=scroll.set)
        self.segments.grid(row=0, column=0, sticky='ew')
        scroll.grid(row=0, column=1, sticky='ns')

    def closed(self):
        path_id = self.closure_by_label[self.closure.get()]
        return {path_id} if path_id else set()

    def mark_pending(self, *_):
        self.route = None
        self.summary.config(text='Route settings changed', fg=INK)
        self.status.config(text='Select Find route to update the directions.')
        self.segments.delete(*self.segments.get_children())
        self.draw_map()

    def plan(self, _event=None):
        origin, destination = self.node_by_name[self.start.get()], self.node_by_name[self.finish.get()]
        algorithm = 'astar' if self.algorithm.get() == 'A*' else 'dijkstra'
        self.route = shortest_route(self.campus, origin, destination, step_free=self.mode.get() == 'Step-free',
                                    algorithm=algorithm, closed=self.closed())
        self.segments.delete(*self.segments.get_children())
        route = self.route
        if route.metres is None:
            self.summary.config(text='No route under these settings', fg=RED)
            self.status.config(text=f'{len(route.visited)} landmarks explored. Check the closure or choose another destination.')
        elif not route.paths:
            self.summary.config(text='You are at your destination', fg=INK)
            self.status.config(text='0 m  ·  start and destination are the same')
        else:
            self.summary.config(text=f'{route.metres:,} m  ·  {self.mode.get()} route', fg=INK)
            self.status.config(text=f'{self.start.get()} to {self.finish.get()}  ·  {len(route.paths)} segments  ·  '
                                    f'{len(route.visited)} landmarks explored by {self.algorithm.get()}')
            for left, right, edge in zip(route.landmarks, route.landmarks[1:], route.paths):
                grade = f' / {edge.grade:g}%' if edge.grade is not None else ''
                self.segments.insert('', 'end', values=(self.campus.landmarks[left].name, self.campus.landmarks[right].name,
                                                       edge.kind.title() + grade, f'{edge.metres} m'))
        self.draw_map()

    def swap(self):
        origin, destination = self.start.get(), self.finish.get()
        self.start.set(destination)
        self.finish.set(origin)
        self.plan()

    def reset(self):
        self.start.set('Main Gate')
        self.finish.set('Library')
        self.mode.set('Step-free')
        self.algorithm.set('A*')
        self.closure.set('None')
        self.explored.set(False)
        self.plan()

    def choose(self, node_id):
        self.finish.set(self.campus.landmarks[node_id].name)
        self.plan()

    def draw_map(self, _event=None):
        if not hasattr(self, 'canvas'):
            return
        canvas = self.canvas
        canvas.delete('all')
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 215 or height < 120:
            return
        coordinates = self.campus.landmarks.values()
        left, right = min(n.x for n in coordinates), max(n.x for n in coordinates)
        top, bottom = min(n.y for n in coordinates), max(n.y for n in coordinates)
        scale = min((width - 202) / (right - left), (height - 67) / (bottom - top))
        self.pins = {node.id: (width / 2 + (node.x - (left + right) / 2) * scale,
                               height / 2 + (node.y - (top + bottom) / 2) * scale) for node in coordinates}
        for i in range(9, width, 23):
            for j in range(9, height, 23):
                canvas.create_rectangle(i, j, i + 1, j + 1, fill=GRID, outline='')
        active = {path.id for path in self.route.paths} if self.route else set()
        visited = set(self.route.visited) if self.route and self.explored.get() else set()
        step_free, closed = self.mode.get() == 'Step-free', self.closed()
        for edge in self.campus.paths.values():
            point_pair = (*self.pins[edge.a], *self.pins[edge.b])
            reason = exclusion(edge, step_free, closed)
            color = RED if reason == 'Closed' else ORANGE if reason else LINE
            options = {'dash': (5, 5)} if reason else {}
            canvas.create_line(*point_pair, fill=color, width=2 if reason else 3, **options)
            if reason == 'Closed':
                x1, y1, x2, y2 = point_pair
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text='×', fill=RED,
                                   font=(self.family, 16, 'bold'))
        for path_id in active:
            edge = self.campus.paths[path_id]
            points = (*self.pins[edge.a], *self.pins[edge.b])
            canvas.create_line(*points, fill=WHITE, width=9, capstyle='round')
            canvas.create_line(*points, fill=BLUE, width=5, capstyle='round')
        origin, destination = self.node_by_name[self.start.get()], self.node_by_name[self.finish.get()]
        anchors = {'top': (0, -12, 's'), 'bottom': (0, 12, 'n'), 'left': (-12, 0, 'e'), 'right': (12, 0, 'w')}
        for node in coordinates:
            x, y = self.pins[node.id]
            tag = f'pin-{node.id}'
            endpoint = node.id in (origin, destination)
            if node.id in visited:
                canvas.create_oval(x - 12, y - 12, x + 12, y + 12, fill='#c8dbe4', outline='')
            radius = 7 if endpoint else 4.5
            fill = BLUE if node.id == origin else TEAL if node.id == destination else WHITE
            canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill=fill,
                               outline=WHITE if endpoint else '#567467', width=2, tags=tag)
            dx, dy, anchor = anchors[node.label]
            label = canvas.create_text(x + dx, y + dy, text=node.name, anchor=anchor, fill=INK,
                                       font=(self.family, 9, 'bold' if endpoint else 'normal'), tags=tag)
            box = canvas.bbox(label)
            backdrop = canvas.create_rectangle(box[0] - 2, box[1], box[2] + 2, box[3], fill=MAP, outline='', tags=tag)
            canvas.tag_lower(backdrop, label)
            canvas.tag_bind(tag, '<Button-1>', lambda _e, node_id=node.id: self.choose(node_id))
            canvas.tag_bind(tag, '<Enter>', lambda _e: canvas.configure(cursor='hand2'))
            canvas.tag_bind(tag, '<Leave>', lambda _e: canvas.configure(cursor=''))
        if scale > 0.5:
            x, y = width - 25 - 50 * scale, height - 15
            canvas.create_line(x, y, x + 50 * scale, y, fill=MUTED, width=2)
            canvas.create_text(x - 6, y, text='50 m', anchor='e', fill=MUTED, font=(self.family, 8))


def main():
    root = tk.Tk()
    CampusPaths(root, load_campus())
    root.mainloop()


if __name__ == '__main__':
    main()
