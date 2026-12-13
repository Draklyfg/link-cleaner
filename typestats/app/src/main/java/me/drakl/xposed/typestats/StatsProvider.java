package me.drakl.xposed.typestats;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import android.os.Binder;
import android.os.Bundle;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** Receives typing counts from the hook running in the Fcitx5 process. */
public class StatsProvider extends ContentProvider {

    static final String PREFS = "stats";

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public Bundle call(String method, String arg, Bundle extras) {
        if (!"add".equals(method) || extras == null) return null;
        // Only accept reports from the Fcitx5 IME process.
        Context ctx = getContext();
        if (ctx == null) return null;
        String[] pkgs = ctx.getPackageManager()
                .getPackagesForUid(Binder.getCallingUid());
        boolean fromIme = false;
        if (pkgs != null) {
            for (String p : pkgs) {
                if ("org.fcitx.fcitx5.android".equals(p)) fromIme = true;
            }
        }
        if (!fromIme) return null;

        int chars = extras.getInt("chars", 0);
        int commits = extras.getInt("commits", 0);
        int paste = extras.getInt("pasteChars", 0);
        if (chars <= 0) return null;

        String today = new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
        SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        prefs.edit()
                .putInt("day_" + today, prefs.getInt("day_" + today, 0) + chars)
                .putInt("day_paste_" + today,
                        prefs.getInt("day_paste_" + today, 0) + paste)
                .putInt("total", prefs.getInt("total", 0) + chars)
                .putInt("total_paste", prefs.getInt("total_paste", 0) + paste)
                .putInt("total_commits", prefs.getInt("total_commits", 0) + commits)
                .apply();
        return null;
    }

    @Override
    public Cursor query(Uri uri, String[] p, String s, String[] a, String o) {
        return null;
    }

    @Override
    public String getType(Uri uri) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int delete(Uri uri, String s, String[] a) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues v, String s, String[] a) {
        return 0;
    }
}
