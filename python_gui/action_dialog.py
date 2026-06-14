from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt


class ActionDialog(QDialog):
    def __init__(self, available_actions, callback, parent=None):
        super().__init__(parent)
        self.setWindowTitle("選擇行動")
        self.callback = callback

        layout = QVBoxLayout()
        self.setLayout(layout)

        label = QLabel("請選擇要進行的動作：")
        layout.addWidget(label)

        # 固定順序，加上「過」
        all_actions = ["吃", "碰", "槓", "胡", "過"]

        button_layout = QHBoxLayout()
        layout.addLayout(button_layout)

        for action in all_actions:
            btn = QPushButton(action)
            btn.setFixedWidth(50)
            btn.clicked.connect(lambda _, a=action: self.choose_action(a))

            # 「過」永遠可按；其他若不在 available_actions 就 disable
            if action != "過" and action not in available_actions:
                btn.setEnabled(False)

            button_layout.addWidget(btn)

        self.setWindowModality(Qt.ApplicationModal)
        self.setFixedSize(300, 120)

    def choose_action(self, action):
        print(f"🎯 [ActionDialog] 選擇動作：{action}")
        if self.callback:
            self.callback(action)
        self.accept()

    def reject(self):
        """處理右上角打叉 = 自動選擇『過』"""
        print("❌ [ActionDialog] 使用者關閉視窗，視同選擇『過』")
        if self.callback:
            self.callback("過")
        super().reject()


class MeldChoiceDialog(QDialog):
    """
    第二層對話框：當選擇了 吃/碰/槓，若有多組可選，讓玩家挑其中一組。
    """
    def __init__(self, action_label, meld_sets, callback, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"選擇{action_label}組合")
        self.callback = callback
        self.meld_sets = meld_sets
        self.action_label = action_label

        layout = QVBoxLayout()
        self.setLayout(layout)

        tip = QLabel(f"可{action_label}的組合（點一下選擇）：")
        layout.addWidget(tip)

        for idx, tiles in enumerate(meld_sets):
            text = " ".join(tiles) if isinstance(tiles, list) else str(tiles)
            btn = QPushButton(text)
            btn.clicked.connect(lambda _, i=idx: self.choose_set(i))
            btn.setMinimumWidth(220)
            layout.addWidget(btn)

        self.setWindowModality(Qt.ApplicationModal)
        base_h = 100 + 40 * len(meld_sets)
        self.setFixedSize(260, min(max(base_h, 160), 480))

    def choose_set(self, idx):
        chosen = self.meld_sets[idx]
        print(f"🀄 [MeldChoiceDialog] 選擇組合：{chosen}")
        if self.callback:
            self.callback(chosen)
        self.accept()

    def reject(self):
        """處理右上角打叉 = 自動選擇『過』"""
        print(f"❌ [MeldChoiceDialog] 使用者關閉 {self.action_label} 視窗，視同選擇『過』")
        if self.callback:
            # 傳回 None，讓外層統一解讀成「過」
            self.callback(None)
        super().reject()



