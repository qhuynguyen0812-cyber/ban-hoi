# Giao tiếp giữa trình duyệt, PHP và Socket.IO

Bàn Hội dùng một điểm vào `/api.php?op=...` trên cùng nguồn với trang web. PHP trả JSON UTF-8. Trình duyệt nhận thông báo ngắn qua WebSocket rồi yêu cầu PHP đọc lại đúng phần dữ liệu của mình. Máy của người chơi không tự tính điểm, tự chia bài hay quyết định kết quả xúc xắc.

## Một lượt từ lúc mở trang

1. Gọi `GET /api.php?op=boot` với cookie hiện có. Kết quả gồm `csrf`, `user`, `canRefresh`, `socket`, `room`, `queued`, `unread`, `games`, `avatars`, `providers`, `stockfish` và trạng thái liên kết. Khi `pulse` báo `renewSoon`, trình duyệt hỗ trợ Web Locks thử gia hạn trước lúc hết quyền truy cập 90 giây. Các thẻ dùng chung khóa và đọc lại `boot` để không đổi mã lần nữa. Hạn cuối phiên không thay đổi. Khi `canRefresh` đúng, thử `POST refresh` rồi đọc lại `boot`.
2. Gửi JSON cho `POST`, đặt `Content-Type: application/json` và `X-CSRF` bằng giá trị vừa nhận. Trình duyệt tự gửi cookie HttpOnly và Origin. PHP kiểm tra Origin đúng với `url` trong cấu hình. Thân yêu cầu tối đa 65.536 byte.
3. Đăng nhập hoặc tạo khách, đọc lại `boot` và mở Socket.IO với vé mới. Khách dùng được `quick`, `join`, `watch`. Thành viên tạo được phòng tùy chỉnh và đấu hạng.
4. Đọc `GET room&id=...`. Khi tới lượt mình, gửi `POST play` kèm mã ván, phiên bản đã đọc, mã lệnh ngẫu nhiên và hành động. Không gửi trạng thái cả bàn.
5. Dùng `view` trong phản hồi Cờ vua và Cờ tướng nếu đúng ván, đúng ghế và đúng phiên bản kế tiếp. Nếu chưa có dữ liệu mới, đọc `GET room` khi nhận `match` hoặc xác nhận HTTP. Bỏ qua phiên bản đã hiển thị. Khi kết thúc, đọc `summary`. Chỉ người có mặt trong ván xem được từng bước bằng `replay`.

Ví dụ sau chạy trên trang Bàn Hội với một phiên QA đang có bàn cờ vua. Đoạn mã chỉ minh họa cách tạo thân yêu cầu từ dữ liệu trả về. Nó không gửi nước đi.

```js
function chessRequest(room, move) {
  const m = room.match
  if (!m || !['chess','co-tuong'].includes(room.slug) || m.me !== m.state.turn) return null
  if (!m.state.legal.includes(move)) return null
  return {
    match: m.id,
    version: m.version,
    command: crypto.randomUUID(),
    withView: true,
    action: { type: 'move', move }
  }
}
```

Với Cờ vua và Cờ tướng, trình duyệt có thể hiển thị ngay nước nằm trong `state.legal` và khóa bàn trong lúc gửi. Lượt, mốc đồng hồ, nhật ký và kết quả do PHP quyết định. Nếu PHP từ chối, giao diện bỏ hình tạm và đồng bộ lại bàn. Khi đã nhận biên nhận nhưng chưa tải được bàn mới, giao diện giữ khóa và chờ đồng bộ.

`view` có cùng cấu trúc với `room.match` của ghế vừa đi. PHP lấy dữ liệu trong cùng giao dịch ghi nước đi. Nếu tín hiệu `match` cho phiên bản kế tiếp đến trước phản hồi trong lúc gửi, trình duyệt đợi tối đa 140 ms rồi đọc lại phòng nếu vẫn thiếu phiên bản đó.

Thành công trả `{"data": ..., "now": ...}`. Lỗi trả `{"error": "...", "now": ...}`. Trường `now` và các hạn `deadline` là mili giây Unix. Cột ngày giờ trong SQL lưu UTC. Tuần, tháng và biểu đồ quản trị theo giờ Việt Nam. Giao diện so giờ máy chủ với trung điểm của lượt khứ hồi nhanh nhất trong tối đa 32 mẫu gần đây, giữ mẫu trong 30 giây và đếm tiếp bằng đồng hồ đơn điệu của trình duyệt. Máy chủ luôn kiểm tra hạn thực.

| HTTP | Cách xử lý |
| --- | --- |
| 400, 413, 415, 422 | Kiểm tra JSON, độ dài, kiểu dữ liệu, giá trị luật hoặc nước đi. |
| 401 | Gia hạn một lần bằng `refresh`. Nếu phiên thực sự hết, đăng nhập lại. |
| 403 | Kiểm tra quyền, mã phòng, vé mời hoặc CSRF. |
| 404, 410 | Phòng đã đóng, tài nguyên không có, mã dùng một lần hết hạn hoặc đã dùng. |
| 409 | Bàn đã đổi, ghế đã có người, tên đã tồn tại hoặc thao tác không còn phù hợp. Đọc lại trạng thái. |
| 429 | Chờ cửa sổ giới hạn kết thúc. |
| 500, 502, 503 | Giữ mã tra cứu nếu có. Kiểm tra dịch vụ và nhật ký riêng của hồ sơ. |

## Đọc dữ liệu bằng GET

Thêm các tham số vào chuỗi truy vấn. `id` là khóa số trong cơ sở dữ liệu. `code` là chuỗi sáu chữ số hiển thị cho người chơi. Các danh sách phân trang trả `items`, `page`, `size` và `total`. Trang đầu là 1.

| op | Tham số chính | Kết quả hoặc quyền |
| --- | --- | --- |
| `boot`, `home` | `home=1` tùy chọn cho `boot` | `GET /api.php?op=boot&home=1` trả thêm `home` gồm `stats`, `rooms`, `leaders`. Danh sách `games` nằm ở cấp ngoài để tránh gửi hai lần. Cấu hình khởi động hoặc dữ liệu trang chủ. Trong `home`, `games[].rooms` và `stats.waiting` đếm tất cả bàn đang chờ của các trò đang bật. `rooms` và `leaders` hiển thị tối đa 5 mục mỗi nhóm. Các số liệu được đọc cùng thời điểm. |
| `ticket` | `auth=1` khi đang đăng nhập | Vé kết nối Socket.IO. Nếu yêu cầu vé cá nhân mà phiên hết hạn, trả 401. |
| `stats` | Công khai | Trả `online`, `includesMe` và `playing`. Mỗi tài khoản có ít nhất một phiên hợp lệ hoạt động trong 25 giây gần nhất được tính một lần, kể cả khách. Máy và người chỉ xem ẩn danh không được tính. `includesMe` cho biết tổng có bao gồm người xem. `playing` đếm phòng đang chơi. Đọc số liệu không gia hạn trạng thái trực tuyến. |
| `pulse` | Phiên hợp lệ, tùy chọn `stats=1` | Đánh dấu có mặt, trả `uid`, phòng, hàng chờ và số thông báo chưa đọc. Với `stats=1`, trả thêm `stats` sau khi đã ghi nhận phiên. |
| `games`, `game` | `q, players, level, duration` hoặc `game` | Danh sách đã lọc hoặc chi tiết một trò theo mã. Độ khó 1–3, thời lượng tính theo phút. |
| `rooms` | `q, game, players, free, state, access, page` | Tìm theo tên tiếng Việt, mã sáu số hoặc trò. `players` là tổng sức chứa từ 2 đến 6, `free` là đúng số ghế còn trống từ 1 đến 5 ở bàn đang chờ. Trạng thái `waiting, full, playing`. Quyền `public, private`. |
| `search` | `q, page` | Trả các nhóm `people, games, rooms`, dùng cho gợi ý và trang tìm kiếm. |
| `ranking` | `game, period, page` | `week`, `month` tính biến động Elo. `all` dùng điểm hiện tại. Để trống trò để tổng hợp. |
| `profile` | `id` hoặc bản thân | Hồ sơ, sở thích, thành tích, quan hệ, thống kê theo trò. Không trả email của người khác. |
| `room` | `id` phòng | Ghế hoặc khán giả đã vào. Trả `seats, rules, watching, match, last`. |
| `history` | `game, page` | Các ván của chính phiên đăng nhập đã kết thúc hoặc bị hủy. |
| `summary` | `id` ván | Kết quả có thể chia sẻ sau ván. Không có bài trên tay. |
| `receipt` | `match` và `command` của lần bấm | Phiên đăng nhập của chính ghế đã gửi nhận `match`, `version` đã lưu và `finished` hiện tại. Trả `null` khi chưa thấy lệnh hoặc lệnh thuộc ghế khác. Không gửi lại nước, không lộ bài. |
| `replay` | `id` ván, `seq` từ 0 đến `version` | Từng trạng thái và nhật ký lân cận, che bài riêng của người khác. |
| `comments` | `game, sort, page` | `sort=likes` để ưu tiên hữu ích. Trả phản hồi, đánh giá của mình và `canReview`. |
| `friends`, `notifications` | Phiên hợp lệ | Quan hệ, danh sách chặn của thành viên hoặc 60 thông báo gần đây. |
| `messages` | `room` hoặc `user`, tùy chọn `before` | Tối đa 50 tin mỗi lần, `more` cho biết còn tin cũ. Khán giả chỉ đọc. |
| `admin` | `type, q, page` | Chỉ quản trị. `overview, users, rooms, games, reports, comments, audit, mail`. |

## Ghi dữ liệu bằng POST

Các trường kiểu cờ dùng JSON `true` hoặc `false`. Trong bảng, `game` nhận một trong `chess, sac, ludo, pho, cau-may, dao-ngoc, co-tuong, den-bien`. Các lựa chọn luật mặc định đã có trong `boot.games[].default_rules`.

| op | Thân yêu cầu và hành vi |
| --- | --- |
| `guest` | `name` tùy chọn, tối đa 32 ký tự. Hiệu lực 24 giờ. |
| `register` | `username, password`, tùy chọn `name, email`. Tên 3–32 chữ ASCII, chữ số, gạch dưới. Mật khẩu từ 8 ký tự, tối đa 72 byte. Phiên khách được nâng cấp tại chỗ. `social=true` chỉ khi hoàn tất đăng ký OAuth. |
| `login`, `logout`, `refresh` | Đăng nhập bằng `username, password`. Hai lệnh sau dùng cookie. JWT truy cập tối đa 15 phút. Phiên làm mới của thành viên tối đa 30 ngày. Xoay mã sau mỗi lần dùng. |
| `forgot`, `reset`, `verify`, `unsubscribe` | Gửi `email` cho `forgot`. Gửi `token` cho ba lệnh còn lại, thêm `password` cho `reset`. |
| `profile.save` | `name, avatar, bio, country, experience, favorites`. Avatar chọn từ danh sách, quốc gia hai chữ, kinh nghiệm `new, sometimes, regular, experienced` hoặc trống. |
| `preferences` | `theme` là `system, light, dark`. Bốn cờ `sound_on, web_on, email_invites, newsletter`. Muốn nhận thư phải xác thực địa chỉ. |
| `password.change`, `email.change`, `email.resend`, `account.delete` | Mật khẩu cũ `current` và `password` mới, `email` mới hoặc `confirm` bằng tên đăng nhập khi xóa. Gửi lại xác nhận không cần tham số. |
| `oauth.begin` | `provider` là `google` hoặc `facebook` đã cấu hình, `intent` là `login, link, unlink`. Liên kết hoặc hủy cần `current`. Trả URL ủy quyền hoặc `unlinked`. Callback `GET /oauth.php?provider=...`. |
| `create`, `settings` | `name, game, capacity, seconds, access, pin, spectators, rules`. Chỉnh phòng gửi thêm `id`, không đổi trò. `access` là `public, pin, invite`. Với phòng riêng, mã bảo vệ là chuỗi đúng sáu chữ số. Thay thiết lập sẽ hủy các vé còn lại và yêu cầu sẵn sàng lại. |
| `quick` | `game, capacity`, tùy chọn `seconds` và `solo`. `solo=true` lấp ghế còn lại bằng máy và bắt đầu ngay. |
| `ranked`, `cancel` | `game, capacity` khi tìm trận. Trả `id` nếu ghép được ngay. Hủy không cần tham số. |
| `join`, `watch` | Luôn gửi `code`. Phòng riêng cần thêm `pin` hoặc `token` một lần từ lời mời. |
| `ready`, `bot`, `kick`, `start`, `leave`, `close` | `id` phòng. Thêm `ready` kiểu cờ cho trạng thái, `seat` từ 1 cho `kick` và tùy chọn cho `bot`. Bỏ trống thì máy ngồi ghế đầu còn trống. Chọn ghế đã có người trả 409, chọn ngoài sức chứa trả 422. Chỉ chủ phòng thêm máy, mời ra, mở ván hoặc đóng phòng đang chờ. |
| `invite` | `id` phòng, tùy chọn `user` là bạn bè. Giao diện gửi `watch: true` để mời xem, kể cả khi ghế vừa trống. Với `watch: false`, nếu phòng vừa đầy hoặc ván đã bắt đầu, máy chủ trả 409 và không tạo vé. Khi bỏ qua `watch`, máy chủ tự xét theo tình trạng bàn. Vé có hạn 15 phút, dùng một lần. Khi bàn đủ ghế hoặc đang chơi và cho phép khán giả, liên kết có dạng `#invite/{code}/watch/{token}`. Vé này chỉ dùng với `watch`. Vé chơi `#invite/{code}/{token}` dùng được với `join` hoặc `watch` nếu được phép. Không ghi token vào nhật ký. |
| `play` | `match, version, command, action` và tùy chọn `withView` cho nước Cờ vua hoặc Cờ tướng. Phản hồi `match, version, finished`, thêm `duplicate` nếu đã nhận cùng lệnh. Chỉ trả thêm `view` khi `withView: true`, hành động là `move` mới của Cờ vua hoặc Cờ tướng và ván còn tiếp tục. |
| `friend` | `user` và `do` thuộc `request, accept, remove, block, unblock`. |
| `message` | `body` từ 1–600 ký tự và `room` hoặc `user`. Chỉ bạn bè được gửi tin riêng. |
| `report`, `support` | Báo cáo gồm `user, reason` và tham chiếu `message, comment` hoặc `match` nếu có. Hỗ trợ dùng `body` từ 3–490 ký tự. |
| `comment`, `like` | `do=new` cần `game, body, stars` từ 1–5 hoặc `parent` để trả lời. `do=edit, delete` dùng `id`. Thích dùng `id, value` kiểu cờ. |
| `read` | `id` thông báo hoặc để trống để đánh dấu tất cả. |
| `admin` | `do, reason` và `id` đối tượng, trừ gửi hàng loạt. Xem nhóm thao tác bên dưới. |

Thời gian mỗi lượt là 15, 30, 45, 60, 90 hoặc 120 giây. `match.deadline` là mốc kết thúc theo mili giây Unix. Trong Phố hội, các thao tác của cùng lượt giữ nguyên hạn. Trong Cờ cá ngựa, tung và chọn ngựa cùng lượt dùng chung hạn, lượt thưởng được cấp hạn mới. Khi hết giờ, worker xử lý các bước bắt buộc, mỗi bước vẫn có phiên bản và sự kiện riêng. Với Cờ vua và Cờ tướng, giới hạn lượt và đồng hồ toàn ván cùng có hiệu lực. Đề nghị hoặc từ chối hòa không dừng đồng hồ.

| Trò | rules | action.type và trường thêm |
| --- | --- | --- |
| Cờ tướng | `clock` 180, 300, 600, 900, 1800 giây mỗi bên | `move` kèm `move` như `h2e2`. `offer, accept, decline` dùng để mời hòa và trả lời. |
| Cờ vua | `clock` 180, 300, 600, 900, 1800 giây mỗi bên | `move` kèm `move` theo tọa độ như `e2e4` hoặc `a7a8n`. Phong cấp `q, r, b, n`. `offer, accept, decline` cho hòa. |
| Sắc màu | `hand` 4–9 | `draw` hoặc `card` với `index` từ 0, `declare` kiểu cờ và `suit` là `r, g, b, y` khi đổi màu. |
| Cờ cá ngựa | `safe` kiểu cờ | `roll` hoặc `horse` với `horse` từ 0–3. |
| Phố hội | `rounds` 8, 12, 18, 25 hoặc 40 | `roll, bail, buy, end` hoặc `sell, build` với `lot` từ 0–39. Giao diện hiển thị ô từ 1 đến 40. |
| Cầu Mây | `wind` 1, 2 hoặc 3, mặc định 2 | `bridge` với `cell` từ 0 (A1) đến 35 (F6), đánh số từ trái sang phải rồi xuống hàng. |
| Đèn Biển | `days` 4, 6 hoặc 8, mặc định 6 | `seal` với `card` là `net, oil, wreck, watch`. Lá `watch` cần thêm `target`. |
| Đảo Ngọc | `voyages` 6, 9 hoặc 12, mặc định 9 | `dive` với `reef` là 0, 1 hoặc 2. `bank` chỉ khi có điểm trên thuyền. |

Ở `den-bien`, `turn` và `target` trong hành động dùng chỉ số từ 0 trong `match.people`. Ví dụ `{"type":"seal","card":"watch","target":2}` canh người thứ ba. Không dùng số ghế vật lý khi phòng có ghế trống. Cấm canh chính mình hoặc người đã rời.

Trong trạng thái bàn, `target` là **đích dầu**. `food, oil, weather, rates, day, days, crew, ready, score, counts` là dữ liệu chung. Khi chưa lật, `ready` chỉ cho biết ai đã úp. Chỉ người còn chơi nhận `myCard, myTarget, goal, progress` của mình. Phản hồi, nhật ký và Socket.IO không công bố lá úp của người khác, nhiệm vụ kín hoặc dự báo thời tiết.

Sau khi lật, `last.picks` liệt kê lá, mục tiêu canh và điểm từng người. Đêm cuối thêm `goal, bonus` và trả `rescue` trong `summary` nếu đêm đã lật. Khi xem lại, đọc `snapshot.last` tại đúng bước đang xem. Nếu `stranded=true`, những người còn lại đều thua. Elo giữ nguyên khi không ai bỏ cuộc.

Với `co-tuong`, `state.board` gồm 90 ký tự theo thứ tự a9 tới i9, rồi a8 tới i8, cuối cùng a0 tới i0. Đỏ là ghế có chỉ số 0 và đi trước. `K A B N R C P` lần lượt là Tướng, Sĩ, Tượng, Mã, Xe, Pháo, Tốt đỏ. Đen dùng chữ thường. Dấu chấm là giao điểm trống. `state.legal` là mảng các chuỗi bốn ký tự từ điểm đi tới điểm đến. Ví dụ `{"type":"move","move":"h2e2"}` đưa Pháo vào giữa. PHP loại nước tự chiếu và lộ mặt Tướng. Máy chủ giữ lịch sử lặp thế và lệnh UCI nội bộ. Khi `state.legal` trống, bên tới lượt thua dù có bị chiếu hay không.

Trong Cầu Mây, `state.legal` cho biết đường xuất phát, cờ `far`, điểm và phần thưởng của từng ô. `nextGust` đếm số cờ mới còn lại tới lượt đổi gió, có giá trị `null` nếu trong ván không còn mốc. Lượt thưởng nhận đồng hồ mới. Trong Đảo Ngọc, `reefs` cho biết phần thưởng và nguy cơ hiện tại. `cargo` là điểm trên thuyền, `gems` đếm màu, `score` là điểm đã cất. Máy chủ gieo sau khi xác thực hành động và lưu kết quả vào `last` để xem lại. Hai trò dùng dữ liệu bàn công khai cho ghế và người xem. Lệnh từ khán giả bị từ chối, chỉ người trong ván có quyền xem lại.

Tất cả nhận `resign`. Hành động `void` chỉ phát sinh từ quản trị. Các thao tác quản trị gồm khóa hoặc mở bằng `status`, phân quyền `role`, chỉnh `game` với `enabled, rules`, kiểm duyệt `comment`, ẩn `message` bị báo cáo, xử lý `report` với `value, reply`, `close` phòng và gửi `broadcast, newsletter` với `title, body`. Mỗi lệnh quản trị cần lý do và được ghi nhật ký.

## Mức máy

Trường `botLevel` ở cấp ngoài cùng của `POST quick` khi `solo=true`, `POST create` hoặc `POST settings` áp dụng cho cả bàn. Ví dụ gửi `{"game":"chess","capacity":2,"solo":true,"botLevel":"strong"}` tới `quick`. Không thêm trường này khi ghép nhanh với người thật hoặc đấu hạng. Mức không hợp lệ trả 422.

| Giá trị | Phạm vi | Cách chọn nước |
| --- | --- | --- |
| `expert` | Mặc định cả tám trò | PHP nâng cao, Stockfish 19 cho Cờ vua, Fairy-Stockfish 14 Largeboard cho Cờ tướng |
| `practice` | Cả tám trò | Máy cơ bản |
| `club`, `strong` | Cờ vua khi `boot.stockfish=true` | Mục tiêu UCI 1.600 và 2.200 Elo |

Phòng dùng mặc định giữ nguyên JSON luật để ghép được với bàn cũ. Ván có ghế máy lưu `match.state.botLevel` từ lúc bắt đầu. Mỗi lượt máy ghi `lastBotEngine` là `basic`, `php`, `stockfish` hoặc `fairy-stockfish`. Tình trạng tệp Stockfish lúc khởi động không bảo đảm tiến trình bên ngoài luôn đáp ứng. Khi cần, PHP sẽ chọn nước dự phòng. Kết quả ván với máy để trống `elo_before` và `elo_after`.

Máy lấy ảnh chụp trạng thái trước khi tính, không giữ khóa phòng khi chờ. Lệnh UCI chỉ có vị trí quân và chuỗi nước đi. Khi ghi, PHP khóa phòng rồi khóa đúng phiên bản ván, kiểm tra lại người điều khiển ghế, luật và đồng hồ. Người thật hết giờ và máy thay người mất kết nối dùng quy tắc tự động riêng. Sắc màu chỉ dùng bài của chính ghế và thông tin công khai để ước lượng.

## Sự kiện Socket.IO

Trình duyệt tải thư viện từ máy chủ Bàn Hội, mở Socket.IO tại `boot.socket.origin` qua WebSocket và cung cấp `ticket` qua hàm `auth` khi kênh mở. Vé có hạn 15 phút. Trình duyệt chủ động thay ở phút 13. Nếu khách đăng nhập khi kết nối đang mở, trình duyệt dùng vé mới nhất cùng nguồn trước lần xác thực đầu tiên. Sau khi đã gửi vé, đổi tài khoản sẽ tạo kết nối mới. Khi kết nối sẵn sàng, trang đọc lại bàn và tin nhắn để lấy cả thay đổi xảy ra trong lúc chờ. Kênh cá nhân do máy chủ suy từ vé. Không có lệnh chọn kênh hay đi quân do trình duyệt gửi qua Socket.IO.

| Sự kiện | Người nhận | Xử lý |
| --- | --- | --- |
| `lobby` | Tất cả | Cập nhật danh mục và phòng chờ. |
| `table` | Người chơi, người xem có liên quan | Đọc lại phòng `id`. Có thể có `closed`. |
| `match` | Người đang theo dõi và người chơi khi kết thúc | Kiểm tra `id, match, version` hoặc `finished`. Đọc `room` hay `summary`. |
| `queue` | Thành viên tìm hạng | Đọc `pulse` và mở bàn `id` nếu ghép được. |
| `chat` | Người ở phòng | Tải lại tin của phòng `id`. |
| `dm` | Hai người trò chuyện | `from, to` và có thể có `moderated`. Không phát nội dung riêng qua kênh chung. |
| `inbox, social, account` | Tài khoản liên quan | Làm mới thông báo, bạn bè hoặc kiểm tra phiên. |
| `broadcast` | Tất cả | Đọc lại thông báo theo quyền. |

## Khi có lệnh đồng thời hoặc mất mạng

- Với `GET room`, `GET summary` và `GET replay`, khi kết nối bị ngắt và trình duyệt vẫn báo có mạng, giao diện đợi 100 ms và thử đọc lại một lần trong cùng hạn 16 giây. Không thử lại do lỗi mạng khi đã nhận mã lỗi HTTP hay đang gửi lệnh ghi. Lỗi 401 có quy trình làm mới phiên riêng.

- Nếu mất phản hồi của `POST play`, giao diện hỏi `GET receipt` bằng đúng mã lệnh trước khi báo cho người chơi. Không tự gửi lại lệnh ghi do lỗi kết nối. Nếu chưa thể xác nhận, kiểm tra lượt trước khi thao tác tiếp.
- Khi kênh trực tiếp gián đoạn, thẻ đang mở bàn, tin riêng hoặc hàng chờ đọc lại bằng HTTP khoảng mỗi 1,5 giây. Nhãn **Dự phòng** báo bàn vẫn đồng bộ được. Khi mất mạng, mở lại cùng trình duyệt để giữ ghế.
- Khi chuyển trang, trình duyệt kiểm tra lại trang và phiên điều hướng trước khi dựng bàn. Phản hồi `replay` đến trễ không được thay đổi quân đang chọn ở ván hiện tại.
- Nếu mất kết nối trong ván hạng, xét mốc 30 giây từ lần báo có mặt cuối và xử lý hạn tới trước. Nếu trùng đúng mili giây với hạn lượt, xét lượt trước. Các ghế cùng hết hạn nối lại nhận cùng thứ hạng. Nếu toàn bộ ghế còn chơi hết hạn cùng lúc, xử hòa giữa họ. Ván bị hủy không tính thành tích.
- Khóa hàng trò chơi khi ghép, hàng phòng trước hàng ván khi ghi. Ràng buộc trong MySQL bảo vệ ghế và ván đang mở. Gửi lại cùng mã lệnh của cùng ghế sẽ nhận phiên bản đã ghi. Hai lệnh khác nhau trên cùng phiên bản không thể cùng được áp dụng.
- `GET invite` không phát vé. Dùng `POST invite`. Vé chưa dùng của người rời ghế hoặc bị mời ra mất hiệu lực, kể cả khi người đó quay lại. Ghép nhanh bỏ qua phòng có ghế người vắng mặt.
- Mỗi nước hợp lệ và thông báo chờ phát cùng nằm trong giao dịch. `bin/worker.php` chuyển theo lô tới `POST /events` nội bộ có chữ ký HMAC và giới hạn thời gian. Node chỉ chuyển tín hiệu. Khi tín hiệu trễ, trình duyệt vẫn đọc định kỳ và đồng bộ lại sau khi có mạng.
- `GET /health.php` kiểm tra PHP và danh mục MySQL. `GET /health` trên cổng Socket.IO trả `banhoi-ws`. Không công khai `/events`. Nhật ký hoạt động hay dữ liệu SQL có thể chứa thông tin riêng, không đưa vào gói chia sẻ.
