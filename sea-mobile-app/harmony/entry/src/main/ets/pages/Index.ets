@Entry
@Component
struct Index {
  @State title: string = "⚡ SEA Platform"
  build() {
    Column() {
      Text(this.title).fontSize(24).fontColor("#FFFFFF")
      Text("Smart Energy Africa · HarmonyOS").fontSize(14).fontColor("#888")
    }.width("100%").height("100%").backgroundColor("#030712").justifyContent(FlexAlign.Center)
  }
}
