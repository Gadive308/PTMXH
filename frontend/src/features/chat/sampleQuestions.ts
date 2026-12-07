export const SAMPLE_QUESTIONS: string[] = [
  'Ai sáng lập BHD?',
  'Ai sáng lập VinFast?',
  'VinFast là công ty con của ai?',
  'Có bao nhiêu công ty mẹ của VinFast?',
  'Ai là CEO của VinFast?',
  'Ai là chủ tịch của VinFast?',
  'Những ai sáng lập công ty mẹ của Bách Hóa Xanh?',
  'Bách Hóa Xanh thuộc công ty mẹ nào?',
  'Alain Kittler có liên hệ gì với The Society Management?',
  'Alain Kittler đã sáng lập công ty nào?',
  'The Society Management là công ty con của ai?',
  'Ai sáng lập Elite Model Management?',
  'Tổ chức nào có PageRank cao nhất?',
  'Doanh nhân nào có PageRank cao nhất?',
  'Có bao nhiêu node Person trong đồ thị?',
  'Có bao nhiêu node Organization trong đồ thị?',
  'Có bao nhiêu community trong mạng?',
  'Community nào lớn nhất?',
  'K-core lớn nhất gồm những node nào?',
  'K-core lớn nhất có bao nhiêu node?',
  'Thành phần liên thông lớn nhất có bao nhiêu node?',
  'Đường đi trung bình trong thành phần liên thông lớn nhất là bao nhiêu?',
  'Đường kính của thành phần liên thông lớn nhất là bao nhiêu?',
  'Mạng này có tính chất small-world không?',
  'Hệ số cụm trung bình của mạng là bao nhiêu?',
  'Modularity của mạng là bao nhiêu?',
  'Ai là người có bậc cao nhất trong đồ thị?',
  'Công ty nào có nhiều công ty con nhất?',
  'Có bao nhiêu công ty con trong đồ thị?',
  'Ai là CEO của TNI King Coffee?',
  'TNI King Coffee có bao nhiêu CEO?',
  'Đặng Lê Nguyên Vũ sáng lập công ty nào?',
  'Lê Hoàng Diệp Thảo có liên hệ gì với TNI King Coffee?',
  'Masan Group có liên hệ gì với VinFast?',
  'Nguyễn Đăng Quang sáng lập công ty nào?',
  'Phạm Nhật Vượng sáng lập công ty nào?',
  'Phạm Nhật Vượng là chủ tịch của công ty nào?',
  'VinFast niêm yết trên sàn nào?',
  'Sở Giao dịch Chứng khoán Hà Nội có PageRank bao nhiêu?',
  'Có bao nhiêu công ty niêm yết trên HOSE?',
  'Ai là người sáng lập Bách Hóa Xanh?',
  'Nguyễn Đức Tài có liên hệ gì với Bách Hóa Xanh?',
  'Có bao nhiêu đường đi từ Bách Hóa Xanh tới Nguyễn Đức Tài trong tối đa 3 bước?',
  'Có bao nhiêu ngân hàng trong đồ thị?',
  'Ngân hàng nào có nhiều kết nối nhất?',
  'Ai là chủ tịch của Hòa Phát?',
  'Trần Đình Long sáng lập công ty nào?',
  'Có bao nhiêu quan hệ FOUNDED trong đồ thị?',
  'Có bao nhiêu quan hệ CEO_OF trong đồ thị?',
  'Ai là người có PageRank cao nhất trong community lớn nhất?',
]

/** Pick `count` distinct sample questions, in random order. */
export function pickSampleQuestions(count = 3): string[] {
  const pool = [...SAMPLE_QUESTIONS]
  for (let i = pool.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[pool[i], pool[j]] = [pool[j], pool[i]]
  }
  return pool.slice(0, Math.min(count, pool.length))
}
