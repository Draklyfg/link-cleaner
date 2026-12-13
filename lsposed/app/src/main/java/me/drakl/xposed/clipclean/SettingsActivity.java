package me.drakl.xposed.clipclean;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.TextView;

public class SettingsActivity extends Activity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // MODE_WORLD_READABLE so the hook side can read it via XSharedPreferences.
        SharedPreferences prefs = getSharedPreferences("config", Context.MODE_WORLD_READABLE);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (20 * getResources().getDisplayMetrics().density);
        root.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText("剪贴板净化 v0.2.0");
        title.setTextSize(22);
        root.addView(title);

        TextView desc = new TextView(this);
        desc.setText("在作用域 App 里清理剪贴板：去掉链接追踪参数，拦截购物/云盘软件自动写入的口令垃圾。改完开关后重启目标 App 生效。");
        desc.setPadding(0, pad / 2, 0, pad);
        root.addView(desc);

        addToggle(root, prefs, "enabled", "启用清理", true);
        addToggle(root, prefs, "block_tokens", "拦截纯口令写入（无链接的营销口令直接丢弃）", true);
        addToggle(root, prefs, "extract_only", "提取纯链接（有链接时只保留链接+提取码）", false);
        addToggle(root, prefs, "clean_on_read", "粘贴时清理（把输入法加进作用域后生效）", true);
        addToggle(root, prefs, "toast", "清理时弹 Toast 提示", true);

        setContentView(root);
    }

    private void addToggle(LinearLayout root, SharedPreferences prefs,
                           String key, String label, boolean def) {
        Switch sw = new Switch(this);
        sw.setText(label);
        sw.setChecked(prefs.getBoolean(key, def));
        sw.setPadding(0, 12, 0, 12);
        sw.setOnCheckedChangeListener((v, checked) ->
                prefs.edit().putBoolean(key, checked).apply());
        root.addView(sw);
    }
}
