class ReportController {
  constructor({ courseModel, settings }) {
    this.courseModel = courseModel;
    this.paidStatus = settings.paymentStatus.PAID;
  }

  async getFinancialReport(_req, res) {
    const rows = await this.courseModel.getFinancialReportRows();
    const coursesMap = new Map();

    for (const row of rows) {
      if (!coursesMap.has(row.course_id)) {
        coursesMap.set(row.course_id, {
          course: row.course_title,
          revenue: 0,
          students: [],
        });
      }

      if (row.enrollment_id !== null) {
        const courseReport = coursesMap.get(row.course_id);
        const paidAmount = row.payment_amount || 0;
        if (row.payment_status === this.paidStatus) {
          courseReport.revenue += paidAmount;
        }
        courseReport.students.push({
          student: row.student_name || 'Unknown',
          paid: paidAmount,
        });
      }
    }

    return res.status(200).json(Array.from(coursesMap.values()));
  }
}

module.exports = ReportController;
