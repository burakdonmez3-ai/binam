package com.example.bina_karti

import android.app.Activity
import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.pm.PackageManager
import android.os.Build
import android.content.Intent
import android.net.Uri
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val planChannelName = "bina_karti/plan"
    private val notificationChannelName = "yan_yana/notifications"
    private val planPickerRequestCode = 9234
    private val notificationPermissionRequestCode = 9235
    private val earthquakeChannelId = "earthquake_alerts"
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
        createEarthquakeNotificationChannel()
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, notificationChannelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "requestPermission" -> {
                        if (Build.VERSION.SDK_INT >= 33 &&
                            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) !=
                            PackageManager.PERMISSION_GRANTED
                        ) {
                            requestPermissions(
                                arrayOf(Manifest.permission.POST_NOTIFICATIONS),
                                notificationPermissionRequestCode
                            )
                            result.success(false)
                        } else {
                            result.success(true)
                        }
                    }
                    "showEarthquake" -> {
                        if (Build.VERSION.SDK_INT >= 33 &&
                            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) !=
                            PackageManager.PERMISSION_GRANTED
                        ) {
                            result.success(false)
                        } else {
                            showEarthquakeNotification()
                            result.success(true)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }

    private fun createEarthquakeNotificationChannel() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val channel = NotificationChannel(
            earthquakeChannelId,
            "Deprem bildirimleri",
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = "Bina deprem tatbikatı ve durum bildirimi uyarıları"
            enableVibration(true)
            lockscreenVisibility = Notification.VISIBILITY_PUBLIC
        }
        getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
    }

    private fun showEarthquakeNotification() {
        val launchIntent = packageManager.getLaunchIntentForPackage(packageName)?.apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val pendingIntent = launchIntent?.let {
            PendingIntent.getActivity(
                this,
                1,
                it,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
        }
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, earthquakeChannelId)
        } else {
            Notification.Builder(this)
        }
        builder
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle("Deprem bildirimi")
            .setContentText("Bina tatbikatı başladı. Durumunu bildir.")
            .setCategory(Notification.CATEGORY_ALARM)
            .setAutoCancel(true)
        if (pendingIntent != null) builder.setContentIntent(pendingIntent)
        getSystemService(NotificationManager::class.java).notify(2701, builder.build())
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
