package me.drakl.xposed.typestats;

import android.app.Application;
import android.content.Context;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * 打字字数统计 — hooks Fcitx5's commitText funnel in the IME process and
 * reports character counts to the module app's ContentProvider.
 * Scope: org.fcitx.fcitx5.android only.
 */
public class MainHook implements IXposedHookLoadPackage {
    private static final String IME_PKG = "org.fcitx.fcitx5.android";
    private static final Uri PROVIDER = Uri.parse("content://me.drakl.xposed.typestats");

    private volatile Context appContext;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int pendingChars = 0;
    private int pendingCommits = 0;
    private int pendingPasteChars = 0;
    private boolean flushScheduled = false;

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lp) {
        if (!lp.packageName.equals(IME_PKG)) return;
        XposedBridge.log("TypeStats: loaded in " + lp.processName);

        XposedHelpers.findAndHookMethod(Application.class, "attach", Context.class,
                new XC_MethodHook() {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (appContext == null) appContext = (Context) param.args[0];
                    }
                });

        try {
            Class<?> svc = XposedHelpers.findClass(
                    "org.fcitx.fcitx5.android.input.FcitxInputMethodService",
                    lp.classLoader);
            XposedHelpers.findAndHookMethod(svc, "commitText", String.class, int.class,
                    new XC_MethodHook() {
                        @Override
                        protected void beforeHookedMethod(MethodHookParam param) {
                            String text = (String) param.args[0];
                            if (text == null || text.isEmpty()) return;
                            int chars = text.codePointCount(0, text.length());
                            synchronized (MainHook.this) {
                                pendingChars += chars;
                                pendingCommits++;
                                // Long single commits are almost always paste /
                                // clipboard-panel inserts, count them apart.
                                if (chars >= 50) pendingPasteChars += chars;
                                if (pendingChars >= 50) {
                                    flushLocked();
                                } else if (!flushScheduled) {
                                    flushScheduled = true;
                                    handler.postDelayed(() -> {
                                        synchronized (MainHook.this) {
                                            flushScheduled = false;
                                            flushLocked();
                                        }
                                    }, 10_000);
                                }
                            }
                        }
                    });
            XposedBridge.log("TypeStats: commitText hooked");
        } catch (Throwable t) {
            XposedBridge.log("TypeStats: hook failed " + t);
        }
    }

    private void flushLocked() {
        if (pendingChars == 0 || appContext == null) return;
        final int chars = pendingChars;
        final int commits = pendingCommits;
        final int paste = pendingPasteChars;
        pendingChars = 0;
        pendingCommits = 0;
        pendingPasteChars = 0;
        new Thread(() -> {
            try {
                Bundle extras = new Bundle();
                extras.putInt("chars", chars);
                extras.putInt("commits", commits);
                extras.putInt("pasteChars", paste);
                appContext.getContentResolver().call(PROVIDER, "add", null, extras);
            } catch (Throwable t) {
                XposedBridge.log("TypeStats: report failed " + t);
            }
        }).start();
    }
}
