return {
  windowGapsIn=3, windowGapsOut=0, singleWindowGapsOut=5, workspaceGaps=8,
  windowRounding=16, windowRoundingPower=2.6, windowBorderSize=1,
  windowOpacity=1.0, blurSize=7, blurPasses=2, shadowRange=0,
  touchpadScrollFactor=1.57,
  kbNextWs={"CTRL + SUPER + Right","SUPER + Page_Down"},
  kbPrevWs={"CTRL + SUPER + Left","SUPER + Page_Up"},
  kbWindowDecreaseWidth={}, kbWindowIncreaseWidth={},
  kbWindowDecreaseHeight={}, kbWindowIncreaseHeight={},
  kbNormalizeWindow={}, kbMoveWindow={}, kbResizeWindow={},
  kbWindowFullscreen="SUPER + ALT + F",
  kbWindowBorderedFullscreen={}, -- Orbit owns Super F
  browser="flatpak run app.zen_browser.zen",
  fileExplorer="nautilus --new-window",
  terminal="ptyxis --new-window",
  shadowEnabled=true,
  blurEnabled=false,
}
