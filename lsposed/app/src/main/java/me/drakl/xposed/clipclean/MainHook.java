package me.drakl.xposed.clipclean;

import android.app.Application;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.widget.Toast;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XSharedPreferences;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * 剪贴板净化 — cleans tracking parameters and 口令 junk out of clipboard
 * writes in scoped apps. Hook point is the app-process ClipboardManager,
 * so it only affects apps the user puts in scope.
 */
public class MainHook implements IXposedHookLoadPackage {
    private static final String MODULE_PKG = "me.drakl.xposed.clipclean";

    private volatile boolean enabled = true;
    private volatile boolean extractOnly = false;
    private volatile boolean blockTokens = true;
    private volatile boolean cleanOnRead = true;
    private volatile boolean showToast = true;
    private volatile Context appContext;

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lp) {
        if (lp.packageName.equals(MODULE_PKG)) return;
        loadPrefs();
        XposedBridge.log("ClipClean: loaded in " + lp.processName);

        XposedHelpers.findAndHookMethod(Application.class, "attach", Context.class,
                new XC_MethodHook() {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (appContext == null) {
                            appContext = (Context) param.args[0];
                        }
                    }
                });

        XposedHelpers.findAndHookMethod(ClipboardManager.class, "setPrimaryClip",
                ClipData.class, new XC_MethodHook() {
                    @Override
                    protected void beforeHookedMethod(MethodHookParam param) {
                        if (!enabled) return;
                        try {
                            ClipData clip = (ClipData) param.args[0];
                            if (clip == null || clip.getItemCount() == 0) return;
                            CharSequence text = clip.getItemAt(0).getText();
                            if (text == null) return;
                            String input = text.toString();
                            Cleaner.Result r = Cleaner.clean(input, extractOnly, blockTokens);
                            if (r.block) {
                                param.setResult(null);
                                toast(r.note);
                                XposedBridge.log("ClipClean: blocked token write in "
                                        + lp.packageName);
                            } else if (!r.text.equals(input)) {
                                CharSequence label = clip.getDescription() != null
                                        ? clip.getDescription().getLabel() : null;
                                param.args[0] = ClipData.newPlainText(label, r.text);
                                toast(r.note);
                            }
                        } catch (Throwable t) {
                            XposedBridge.log("ClipClean: hook error " + t);
                        }
                    }
                });

        // Read side: for IME scope （小企鹅/Gboard), clean at paste time so
        // junk from apps outside the write-side scope is caught too.
        XposedHelpers.findAndHookMethod(ClipboardManager.class, "getPrimaryClip",
                new XC_MethodHook() {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (!enabled || !cleanOnRead) return;
                        try {
                            ClipData clip = (ClipData) param.getResult();
                            if (clip == null || clip.getItemCount() == 0) return;
                            CharSequence text = clip.getItemAt(0).getText();
                            if (text == null) return;
                            String input = text.toString();
                            Cleaner.Result r = Cleaner.clean(input, extractOnly, blockTokens);
                            if (r.block) {
                                param.setResult(ClipData.newPlainText(null, ""));
                                toast(r.note);
                            } else if (!r.text.equals(input)) {
                                CharSequence label = clip.getDescription() != null
                                        ? clip.getDescription().getLabel() : null;
                                param.setResult(ClipData.newPlainText(label, r.text));
                                toast(r.note);
                            }
                        } catch (Throwable t) {
                            XposedBridge.log("ClipClean: read hook error " + t);
                        }
                    }
                });
    }

    private void loadPrefs() {
        try {
            XSharedPreferences prefs = new XSharedPreferences(MODULE_PKG, "config");
            prefs.reload();
            enabled = prefs.getBoolean("enabled", true);
            extractOnly = prefs.getBoolean("extract_only", false);
            blockTokens = prefs.getBoolean("block_tokens", true);
            cleanOnRead = prefs.getBoolean("clean_on_read", true);
            showToast = prefs.getBoolean("toast", true);
        } catch (Throwable ignored) {
        }
    }

    private void toast(String note) {
        if (!showToast || note == null) return;
        Context ctx = appContext;
        if (ctx == null) return;
        new Handler(Looper.getMainLooper()).post(() ->
                Toast.makeText(ctx, note, Toast.LENGTH_SHORT).show());
    }
}
