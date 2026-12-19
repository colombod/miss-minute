import Foundation
import AVFoundation
// Preload prompts before the single connection. No output before a trigger.
let ids = [1,2,4,5,6]
guard CommandLine.arguments.count == 6 else { exit(2) }
let players = try CommandLine.arguments.dropFirst().map {
    try AVAudioPlayer(contentsOf: URL(fileURLWithPath:$0))
}
for player in players { guard player.prepareToPlay() else { exit(3) } }
print("prepared")
fflush(stdout)
for (i,id) in ids.enumerated() {
    guard let command=readLine() else { exit(0) }
    guard command == String(id), !players.contains(where: {$0.isPlaying}),
          players[i].play() else { exit(4) }
    print(id)
    fflush(stdout)
}
while players.last!.isPlaying { Thread.sleep(forTimeInterval: 0.02) }
