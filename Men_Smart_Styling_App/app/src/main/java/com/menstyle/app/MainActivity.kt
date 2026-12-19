package com.menstyle.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import com.menstyle.app.ui.MenStyleApp
import com.menstyle.app.ui.theme.MenStyleTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MenStyleTheme { MenStyleApp() }
        }
    }
}
