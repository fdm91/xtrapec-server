"""Download-only XLSX report from committed outcome records, not PEC contents."""
from tempfile import SpooledTemporaryFile
from sqlalchemy import select
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from app.models import RuleRunResult
from app.services.rule_runs import own_job,out,utc

LABELS={
    'changed':('Modificata','Changed'), 'skipped':('Saltata','Skipped'),
    'failed':('Fallita','Failed'), 'not_processed':('Non elaborata','Not processed'),
    'state_changed':('Stato o condizioni cambiati dopo l’anteprima','State or conditions changed after preview'),
    'message_missing':('PEC non più disponibile','Message no longer available'),
    'reply_in_progress':('Risposta in corso','Reply in progress'),
    'target_user_denied':('Utente destinatario non autorizzato','Target user not authorized'),
    'target_group_denied':('Gruppo destinatario non autorizzato','Target group not authorized'),
    'message_not_eligible':('PEC non idonea all’assegnazione','Message not eligible for assignment'),
    'assignment_rejected':('Operazione non consentita per questa PEC','Action not permitted for this message'),
    'integrity_conflict':('Conflitto di integrità nel database','Database integrity conflict'),
    'validation_failed':('Validazione della regola o dei permessi non riuscita','Rule or permission validation failed'),
    'operator_denied':('Operatore non più autorizzato','Operator no longer authorized'),
    'rule_changed':('Regola modificata o non più attiva','Rule changed or no longer active'),
    'label_unavailable':('Etichetta non disponibile','Label unavailable'),
    'processing_failed':('Errore di elaborazione; verificare i log tecnici','Processing error; review technical logs'),
    'cancelled':('Esecuzione annullata','Execution cancelled'),
    'expired':('Esecuzione scaduta','Execution expired'),
    'completed':('Completata','Completed'),
    'applied':('Modifica applicata','Change applied'),
    'assignment':('Assegnazione','Assignment'), 'state':('Stato','Status'), 'label':('Etichetta','Label'),
}


def report(db,box_id,job_id,actor,locale='it'):
    job=own_job(db,box_id,job_id,actor,True)
    if not out(job)['report_available']:
        raise HTTPException(409,'Report non disponibile per questa esecuzione')
    # Limit all data to this actor's completed run, and require current curator ACL.
    en=locale=='en'
    def t(it,english):return english if en else it
    def label(code):
        if code.startswith('applied_'):
            return t('Modifica applicata: ','Change applied: ')+', '.join(label(v) for v in code.split('_')[1:])
        return LABELS.get(code,('Errore non classificato','Unclassified error'))[int(en)]
    wb=Workbook(write_only=True)
    stream=SpooledTemporaryFile(max_size=2*1024*1024,mode='w+b')
    # Force strings to text, including rule names beginning with formula characters.
    def append(ws,values,header=False):
        cells=[]
        for v in values:
            c=WriteOnlyCell(ws,value=v)
            if isinstance(v,str):c.data_type='s'
            if header:c.font=Font(bold=True)
            cells.append(c)
        ws.append(cells)
    summary=wb.create_sheet(t('Riepilogo','Summary'))
    summary.column_dimensions['A'].width=29;summary.column_dimensions['B'].width=65
    append(summary,[t('Campo','Field'),t('Valore','Value')],True)
    pending=max(0,job.matched-job.changed-job.skipped-job.failed_count)
    status=t('Completata con errori','Completed with errors') if job.status=='completed' and job.failed_count else t('Completata con avvisi','Completed with warnings') if job.status=='completed' and job.skipped else label(job.status)
    for a,b in [(t('ID esecuzione','Run ID'),job.id),(t('Regola','Rule'),job.rule_name),(t('ID casella','Mailbox ID'),job.mailbox_id),(t('Stato','Status'),status),(t('Confermata (UTC)','Confirmed (UTC)'),utc(job.confirmed_at).isoformat()),(t('Ultimo aggiornamento (UTC)','Last update (UTC)'),utc(job.updated_at).isoformat()),(t('PEC interessate','Matching messages'),job.matched),(t('PEC modificate','Changed messages'),job.changed),(t('PEC saltate','Skipped messages'),job.skipped),(t('PEC fallite','Failed messages'),job.failed_count),(t('PEC non elaborate','Unprocessed messages'),pending),(t('Motivo arresto','Stop reason'),label(job.error_code) if job.error_code else '')]:
        append(summary,[a,b])
    sheet=None;count=0
    # Excel supports at most 1,048,576 rows per sheet; split without truncation.
    try:
        query=select(RuleRunResult).where(RuleRunResult.run_id==job.id).order_by(RuleRunResult.message_id).execution_options(yield_per=500)
        for row in db.scalars(query):
            if count%1048575==0:
                sheet=wb.create_sheet(f"{t('Esiti','Results')} {count//1048575+1}")
                sheet.freeze_panes='A2'
                for col,width in [('A',40),('B',20),('C',72),('D',40)]:sheet.column_dimensions[col].width=width
                append(sheet,[t('ID PEC','Message ID'),t('Esito','Outcome'),t('Motivazione','Reason'),t('Codice esito','Reason code')],True)
            append(sheet,[row.message_id,label(row.outcome),label(row.reason),row.reason]);count+=1
        if count!=job.matched:raise HTTPException(409,'Report non disponibile per questa esecuzione')
        wb.save(stream);stream.seek(0)
    except Exception:
        stream.close()
        # Close write-only worksheets on error so temporary worksheet files are removed.
        for ws in wb.worksheets:
            if not ws.closed:ws.close()
            try:ws._writer.cleanup()
            except (AttributeError,FileNotFoundError,ValueError):pass
        raise
    finally:wb.close()
    def chunks():
        try:
            while data:=stream.read(64*1024):yield data
        finally:stream.close()
    return StreamingResponse(chunks(),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename="rule-run-{job.id}.xlsx"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
