package com.menstyle.app

import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isHeading
import androidx.compose.ui.test.onAllNodesWithTag
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import com.menstyle.app.data.CatalogueContent
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

class MenStyleNavigationTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()

    @Test fun primaryDestinationsExposeTheirStateContracts() {
        rule.onNodeWithText("Explore").performClick()
        rule.onNodeWithText("Explore curated looks").assertExists()
        rule.onNodeWithText("Featured lookbook").assertExists()
        rule.onNodeWithText("Olive knit and cream").assertExists()
        rule.onAllNodesWithTag("catalogue-outfit-board")[0].assertExists()
        rule.onNodeWithText("Wardrobe").performClick()
        rule.onNodeWithText("Add a garment").assertExists()
        rule.onNodeWithText("Style Me").performClick()
        rule.onNode(hasText("Style Me Generator") and isHeading()).assertExists()
        rule.onNodeWithText("Planner").performClick()
        rule.onNodeWithText("Weekly Planner").assertExists()
    }

    @Test fun wardrobeEditorExposesManualAndPrivatePhotoControls() {
        rule.onNodeWithText("Wardrobe").performClick()
        rule.onNodeWithTag("garment-name").assertExists()
        rule.onNodeWithTag("garment-colour").assertExists()
        rule.onNodeWithTag("selected-colour-swatch").assertExists()
        rule.onNodeWithTag("wardrobe-garment-preview").assertExists()
        rule.onNodeWithText("Choose photo").assertExists()
        rule.onNodeWithText("Take photo").assertExists()
    }

    @Test fun styleMeGeneratorKeepsOnlyExactPhotographedOutfitPreviews() {
        rule.onNodeWithText("Style Me").performClick()
        rule.onNode(hasText("Style Me Generator") and isHeading()).assertExists()
        rule.onNodeWithTag("generate-outfits").performClick()
        rule.onNodeWithTag("mix-match-preview").assertExists()
        rule.onNodeWithTag("next-photographed-look").performClick()
        rule.onNodeWithTag("mix-match-preview").assertExists()
    }

    @Test fun plannerExposesOfflineAssignmentAndReminderControls() {
        rule.onNodeWithText("Planner").performClick()
        rule.onNodeWithTag("auto-plan-week").assertExists()
        rule.onNodeWithText("Evening preparation reminder").assertExists()
        rule.onNodeWithText("Save reminder settings").assertExists()
    }

    @Test fun careAnalyticsScreenExposesOfflineActions() {
        rule.onNodeWithText("Settings").performClick()
        rule.onNodeWithTag("open-care-analytics").performClick()
        rule.onNodeWithText("Care, analytics & shopping").assertExists()
        rule.onNodeWithText("Care queue").assertExists()
    }

    @Test fun backupScreenExposesEncryptedExportAndVerifiedRestoreControls() {
        rule.onNodeWithText("Settings").performClick()
        rule.onNodeWithTag("open-backup-privacy").performClick()
        rule.onNodeWithText("Backup & privacy").assertExists()
        rule.onNodeWithTag("export-encrypted-backup").assertExists()
        rule.onNodeWithTag("import-encrypted-backup").assertExists()
    }

    @Test fun photoAssessmentDisclosesLocalManualFallbackControls() {
        rule.onNodeWithText("Settings").performClick()
        rule.onNodeWithTag("open-photo-assessment").performClick()
        rule.onNodeWithText("Photo outfit assessment").assertExists()
        rule.onNodeWithTag("analyse-photo-picker").assertExists()
        rule.onNodeWithTag("analyse-camera-preview").assertExists()
        rule.onNodeWithText("Optional cloud assessment").assertExists()
    }

    @Test fun everyPublishedPhotorealisticLookHasItsOwnBundledDrawable() {
        val published = CatalogueContent.looks.filter {
            it.previewKind == "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"
        }
        assertEquals(25, published.size)
        published.forEach { outfit ->
            val drawableId = rule.activity.resources.getIdentifier(
                "${outfit.id.replace('-', '_')}_realistic", "drawable", rule.activity.packageName
            )
            assertTrue("Missing exact photo asset for ${outfit.id}", drawableId != 0)
        }
    }
}
