# Flutter & Firebase Messaging R8/ProGuard rules
-keep class vn.benxehue.benxehue_mobile.** { *; }
-keepclassmembers class * {
    @androidx.annotation.Keep <fields>;
    @androidx.annotation.Keep <methods>;
}
-dontwarn com.google.firebase.**
-dontwarn okhttp3.**
