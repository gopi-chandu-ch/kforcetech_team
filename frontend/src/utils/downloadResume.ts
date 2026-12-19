import { jsPDF } from 'jspdf';
import { Candidate } from '../types';
import { api } from '../services/api';

export async function downloadCandidateResume(candidate: Candidate): Promise<void> {
  if (!candidate.resumeId) {
    alert('This candidate does not have an uploaded resume.');
    return;
  }
  try {
    await api.downloadResume(
      candidate.resumeId,
      candidate.resumeFileName || `${candidate.fullName.replace(/\s+/g, '_')}_Resume.pdf`,
    );
  } catch (error) {
    alert(error instanceof Error ? error.message : 'Resume download failed.');
  }
}

export function downloadH1BCopy(candidate: Candidate) {
  const fileName = `${candidate.fullName.replace(/\s+/g, '_')}_H1B_Copy.pdf`;
  const doc = new jsPDF({ orientation: 'portrait', unit: 'pt', format: 'a4' });
  const purple = [59, 35, 132];
  const orange = [245, 124, 0];

  doc.setFillColor(purple[0], purple[1], purple[2]);
  doc.rect(0, 0, 595, 60, 'F');
  doc.setFillColor(orange[0], orange[1], orange[2]);
  doc.rect(0, 60, 595, 3, 'F');
  doc.setTextColor(255, 255, 255);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(14);
  doc.text('USCIS / CONSULAR H-1B ATTESTATION & VISA FOIL COPY', 40, 36);
  doc.setTextColor(30, 41, 59);
  doc.setFontSize(11);
  doc.text(`Candidate Beneficiary: ${candidate.fullName}`, 40, 100);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9.5);
  doc.text(`Visa Classification: ${candidate.workAuthType}`, 40, 125);
  doc.text(`H-1B Petition Expiry: ${candidate.h1bValidityDate}`, 40, 145);
  doc.text(`Visa Stamping Status: ${candidate.stampingStatus}`, 40, 165);
  doc.text(`Consular Post: ${candidate.stampingConsularPost || 'Hyderabad Consulate'}`, 40, 185);
  doc.text(`I-94 Expiry: ${candidate.i94ValidityDate}`, 40, 205);
  doc.text(`Submitted By: ${candidate.recruiterName} (${candidate.recruiterId})`, 40, 225);
  doc.text(`Reviewed & Approved By: ${candidate.reviewedBy || 'Super Admin Manohar'}`, 40, 245);
  doc.save(fileName);
}
