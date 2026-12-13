package me.drakl.xposed.typestats;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Locale;

public class SettingsActivity extends Activity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        SharedPreferences prefs = getSharedPreferences(StatsProvider.PREFS, Context.MODE_PRIVATE);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (20 * getResources().getDisplayMetrics().density);
        root.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText("打字字数统计 v0.1.0");
        title.setTextSize(22);
        root.addView(title);

        TextView body = new TextView(this);
        body.setTextSize(16);
        body.setPadding(0, pad / 2, 0, pad);
        body.setText(buildReport(prefs));
        root.addView(body);

        Button reset = new Button(this);
        reset.setText("清空统计");
        reset.setOnClickListener(v -> {
            prefs.edit().clear().apply();
            body.setText(buildReport(prefs));
        });
        root.addView(reset);

        setContentView(root);
    }

    private String buildReport(SharedPreferences prefs) {
        SimpleDateFormat fmt = new SimpleDateFormat("yyyy-MM-dd", Locale.US);
        Calendar cal = Calendar.getInstance();
        String today = fmt.format(cal.getTime());
        int todayChars = prefs.getInt("day_" + today, 0);
        int todayPaste = prefs.getInt("day_paste_" + today, 0);
        int total = prefs.getInt("total", 0);
        int totalPaste = prefs.getInt("total_paste", 0);
        int commits = prefs.getInt("total_commits", 0);

        StringBuilder sb = new StringBuilder();
        sb.append("今日打字：").append(todayChars - todayPaste).append(" 字\n");
        sb.append("今日粘贴：").append(todayPaste).append(" 字\n");
        sb.append("累计打字：").append(total - totalPaste).append(" 字\n");
        sb.append("累计粘贴：").append(totalPaste).append(" 字\n");
        sb.append("累计上屏次数：").append(commits).append("\n\n");
        sb.append("近 7 天（打字+粘贴）：\n");
        for (int i = 0; i < 7; i++) {
            String day = fmt.format(cal.getTime());
            sb.append(day).append("  ")
                    .append(prefs.getInt("day_" + day, 0)).append(" 字\n");
            cal.add(Calendar.DAY_OF_YEAR, -1);
        }
        sb.append("\n作用域只勾小企鹅输入法即可；统计在上屏时累计，粘贴的长文本单独计。");
        return sb.toString();
    }
}
