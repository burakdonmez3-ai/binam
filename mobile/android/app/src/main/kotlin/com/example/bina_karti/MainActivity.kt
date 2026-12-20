package com.example.bina_karti

import android.app.Activity
import android.content.Intent
import android.net.Uri
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val planChannelName = "bina_karti/plan"
    private val planPickerRequestCode = 9234
    private var pendingPlanResult: MethodChannel.Result? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, planChannelName)
            .setMethodCallHandler { call, result ->
                if (call.method != "pickPlanImage") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                if (pendingPlanResult != null) {
                    result.error("picker_busy", "A plan picker is already open.", null)
                    return@setMethodCallHandler
                }
                pendingPlanResult = result
                val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "image/*"
                }
                startActivityForResult(intent, planPickerRequestCode)
            }
    }

    @Deprecated("Deprecated in Android, retained for Flutter activity result handling")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != planPickerRequestCode) return
        val result = pendingPlanResult ?: return
        pendingPlanResult = null
        val uri: Uri? = if (resultCode == Activity.RESULT_OK) data?.data else null
        if (uri != null) {
            try {
                contentResolver.takePersistableUriPermission(
                    uri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION
                )
            } catch (_: SecurityException) {
                // The selected URI remains readable for the current app session.
            }
        }
        result.success(uri?.toString())
    }
}
