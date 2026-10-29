import { createContext } from 'react';

export const ViewContext = createContext(null);
export const statusLabels = {pending:'未开始', in_progress:'正在进行', blocked:'阻塞', ai_done:'AI完成', done:'完成'};
